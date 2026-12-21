from datetime import datetime, timezone
from typing import Any
import urllib.parse

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse

from ..core.config import settings
from ..db.mongo import mongo
from ..api.deps import get_current_user
from ..schemas.auth import LoginRequest, SendCodeRequest, VerifyCodeRequest
from ..schemas.ai import ChatRequest, GeneratePlanRequest, GeneratePlanResponse, PlanMatchesRequest
from ..schemas.places import AutocompleteRequest
from ..schemas.profile import ProfilePhotoRequest, ProfileUpdateRequest
from ..schemas.share import ShareVideoRequest
from ..services.auth_codes import consume_code, generate_code, save_code, verify_code, get_code
from ..services.email_service import send_email, get_verification_email_html, get_password_reset_email_html
from ..services.itinerary_service import generate_plan
from ..services.user_service import (
    create_user,
    get_user_by_email,
    update_user_password,
    update_user_profile,
    delete_user,
    verify_password,
)
from ..services.auth_service import jwt_auth, oauth_service
from ..services.chat_service import rag_answer
from ..data.bangladesh import DIVISIONS, dataset_payload, detect_district, detect_district_async, districts_payload, resolve_origin, suggest_places, suggest_destination_options
from ..services.trip_estimator import match_places, nearby_destinations
from ..services.video_service import is_valid_social_video_url
from ..services.image_service import get_hotel_image
from ..core.rate_limiter import limiter

router = APIRouter()

def get_base_url() -> str:
    return settings.BASE_URL

def get_default_frontend_url() -> str:
    if settings.FRONTEND_URLS:
        return settings.FRONTEND_URLS.split(",")[0].strip().rstrip("/")
    return "http://localhost:5173"


def get_frontend_url_from_state(state: str | None) -> str:
    default_url = get_default_frontend_url()
    if not state:
        return default_url
    try:
        decoded_state = urllib.parse.unquote(state)
        valid_origins = [url.strip().rstrip("/") for url in settings.FRONTEND_URLS.split(",") if url.strip()] + ["http://localhost:5173", "http://127.0.0.1:5173"]
        if decoded_state in valid_origins:
            return decoded_state
    except Exception:
        pass
    return default_url


@router.get("/")
async def root() -> dict[str, str]:
    return {"message": "ExploreBD API is running properly 🚀"}


def _extract_user_id(claims: dict[str, Any]) -> str:
    return (
        claims.get("uid")
        or claims.get("user_id")
        or claims.get("sub")
        or claims.get("userId")
        or ""
    )


def _extract_user_email(claims: dict[str, Any]) -> str:
    return claims.get("email") or ""


def _validate_password_rules(pw: str) -> None:
    if (
        len(pw) < 8
        or not any(c.isupper() for c in pw)
        or not any(c.islower() for c in pw)
        or not any(c.isdigit() for c in pw)
        or not any(not c.isalnum() for c in pw)
    ):
        raise HTTPException(
            status_code=400,
            detail="Password must be 8+ chars with 1 uppercase, 1 lowercase, 1 number and 1 special char.",
        )


def _validate_email_domain(email: str) -> None:
    allowed_domains = {
        "gmail.com",
        "googlemail.com",
        "microsoft.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "msn.com",
        "yahoo.com",
        "yahoo.co.in",
        "yahoo.co.uk",
        "ymail.com",
        "icloud.com",
        "me.com",
        "mac.com",
        "proton.me",
        "protonmail.com",
        "aol.com",
        "zoho.com",
        "zohomail.com",
        "gmx.com",
        "gmx.net",
        "mail.com",
        "yandex.com",
        "yandex.ru",
        "fastmail.com",
        "tutanota.com",
        "tutanota.de",
        "rediffmail.com",
        "mail.ru",
        "qq.com",
        "naver.com",
        "daum.net",
        "kakao.com",
        "cox.net",
        "comcast.net",
        "verizon.net",
        "att.net",
        "btinternet.com",
    }
    parts = email.split("@", 1)
    if len(parts) < 2:
        raise HTTPException(status_code=400, detail="Invalid email format.")
    domain = parts[1].lower()
    is_edu = domain.endswith(".edu") or ".edu." in domain
    if not is_edu and domain not in allowed_domains:
        raise HTTPException(
            status_code=400,
            detail="Registration is only allowed for trusted email providers or educational domains.",
        )


@router.get("/api/health")
async def health() -> dict:
    from ..core.config import settings
    return {
        "status": "ok",
        "ai": {
            "gemini": bool(settings.GEMINI_API_KEY),
            "groq": bool(settings.GROQ_API_KEY),
        },
        "live_data": {
            "weather": bool(settings.OPENWEATHER_API_KEY),
            "search": bool(settings.SERPAPI_KEY or settings.TAVILY_API_KEY or settings.SERPER_API_KEY),
            "google_maps": bool(settings.GOOGLE_MAPS_API_KEY),
        },
    }


@router.get("/api/places/autocomplete")
@limiter.limit("60/minute")
async def places_autocomplete(query: str, request: Request, kind: str = "origin") -> JSONResponse:
    """Bangladesh-only suggestions from the built-in real places data."""
    suggestions = suggest_places(query=query, kind=kind)
    return JSONResponse({"suggestions": suggestions})


@router.get("/api/bangladesh/districts")
@limiter.limit("60/minute")
async def bangladesh_districts(request: Request) -> dict[str, Any]:
    """All 64 districts with real places, railway stations, airports and bus terminals.

    Includes the full places and stations lists with details and photos.
    """
    payload = dataset_payload()
    payload["divisions"] = DIVISIONS
    return payload


@router.get("/api/images/hotel")
@limiter.limit("50/minute")
async def fetch_hotel_image(name: str, location: str, request: Request) -> dict[str, str | None]:
    try:
        image_url = await get_hotel_image(name, location)
        return {"imageUrl": image_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/auth/send-code")
@limiter.limit("20/minute")
async def auth_send_code(req: SendCodeRequest, request: Request) -> dict[str, Any]:
    purpose = req.purpose
    if purpose not in ("signup", "forgot_password"):
        raise HTTPException(status_code=400, detail="Invalid purpose")

    _validate_email_domain(req.email)
    code = generate_code()
    # NOTE: store hash only.
    await save_code(email=req.email, purpose=purpose, code=code)

    body_text = f"Your ExploreBD verification code is: {code}\n\nThis code expires in 10 minutes."
    
    full_name = ""
    if purpose == "signup" and getattr(req, "fullName", None):
        full_name = req.fullName
    elif purpose == "forgot_password":
        user = await get_user_by_email(req.email)
        if user:
            full_name = user.get("fullName", "")
            
    if purpose == "signup":
        subject = "ExploreBD: Verify your email address"
        body_html = get_verification_email_html(full_name, code)
    else:
        subject = "ExploreBD: Password Reset"
        body_html = get_password_reset_email_html(full_name, code)

    try:
        await send_email(req.email, subject, body_text, body_html)
        print(f"Email sent successfully to {req.email}")
    except Exception as e:
        # For development: if email fails, still return success but log the code
        print(f"Email failed but continuing: {e}")
        print(f"USE THIS VERIFICATION CODE: {code}")
        if settings.is_production:
            raise HTTPException(status_code=500, detail="Failed to send verification email. Please try again later.")
    
    # Also store in MongoDB for easy debugging
    print(f"Verification code stored in MongoDB: {code} for {req.email} ({purpose})")
    
    return {"ok": True, "purpose": purpose}


@router.get("/api/debug/verification-codes/{email}")
async def debug_get_codes(email: str) -> dict[str, Any]:
    """Debug endpoint to retrieve verification codes from MongoDB (development only)."""
    if settings.is_production:
        raise HTTPException(status_code=404, detail="Not found")
    await mongo.connect()
    
    # Get latest codes for both purposes
    signup_code = await get_code(email=email, purpose="signup")
    forgot_code = await get_code(email=email, purpose="forgot_password")
    
    return {
        "email": email,
        "signup_code": signup_code,
        "forgot_password_code": forgot_code,
        "note": "For development only. In production, remove this endpoint."
    }


@router.post("/api/auth/verify-code")
@limiter.limit("20/minute")
async def auth_verify_code(req: VerifyCodeRequest, request: Request, response: Response) -> dict[str, Any]:
    if req.purpose not in ("signup", "forgot_password"):
        raise HTTPException(status_code=400, detail="Invalid purpose")

    _validate_email_domain(req.email)
    ok = await verify_code(email=req.email, purpose=req.purpose, code=req.code)
    if not ok:
        raise HTTPException(status_code=400, detail="Invalid or expired verification code")

    # Consume so code can't be reused.
    await consume_code(email=req.email, purpose=req.purpose, code=req.code)

    if req.purpose == "signup":
        if not req.fullName or not req.password:
            raise HTTPException(status_code=400, detail="fullName and password are required for signup")
        _validate_password_rules(req.password)

        try:
            user_id = await create_user(email=req.email, full_name=req.fullName, password=req.password)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

        access_token = jwt_auth.create_access_token({"sub": user_id, "email": req.email, "fullName": req.fullName})
        
        response.set_cookie(
            key="accessToken",
            value=access_token,
            httponly=True,
            secure=settings.is_production,
            samesite="none" if settings.is_production else "lax",
            max_age=3600 * 24 * 7
        )
        
        return {"accessToken": access_token}

    # forgot password
    if not req.newPassword:
        raise HTTPException(status_code=400, detail="newPassword is required for forgot password")
    _validate_password_rules(req.newPassword)

    try:
        await update_user_password(email=req.email, password=req.newPassword)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"ok": True}


@router.post("/api/auth/login")
@limiter.limit("20/minute")
async def auth_login(req: LoginRequest, request: Request, response: Response) -> dict[str, str]:
    _validate_email_domain(req.email)
    user = await get_user_by_email(req.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not await verify_password(req.password, user.get("passwordHash", "")):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = jwt_auth.create_access_token({
        "sub": str(user["_id"]),
        "email": user["email"],
        "fullName": user.get("fullName", "")
    })
    
    response.set_cookie(
        key="accessToken",
        value=access_token,
        httponly=True,
        secure=settings.is_production,
        samesite="none" if settings.is_production else "lax",
        max_age=3600 * 24 * 7
    )
    
    return {"accessToken": access_token}


@router.post("/api/auth/logout")
async def auth_logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(
        key="accessToken",
        httponly=True,
        secure=settings.is_production,
        samesite="none" if settings.is_production else "lax",
    )
    return {"ok": True}


@router.get("/api/auth/google")
async def auth_google_login(state: str | None = None):
    base_url = get_base_url()
    encoded_state = urllib.parse.quote(state) if state else ""
    redirect_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?client_id={settings.GOOGLE_CLIENT_ID}"
        f"&redirect_uri={base_url}/api/auth/google/callback"
        f"&scope=openid%20email%20profile&response_type=code&state={encoded_state}"
    )
    return RedirectResponse(url=redirect_url)


@router.get("/api/auth/google/callback")
async def auth_google_callback(code: str | None = None, error: str | None = None, state: str | None = None):
    if error:
        raise HTTPException(status_code=400, detail={"provider": "google", "error": error})
    if not code:
        raise HTTPException(
            status_code=400,
            detail="Google callback is missing the authorization code. Verify the redirect URI in your Google OAuth settings.",
        )

    base_url = get_base_url()
    user_info = await oauth_service.get_google_user_info(code, f"{base_url}/api/auth/google/callback")
    user = await get_user_by_email(user_info["email"])
    if not user:
        user_id = await create_user(
            email=user_info["email"],
            full_name=user_info.get("name", ""),
            password="",
            profile_image_base64=user_info.get("picture"),
        )
        user = {
            "_id": user_id,
            "email": user_info["email"],
            "fullName": user_info.get("name", ""),
            "profileImageBase64": user_info.get("picture"),
        }
    else:
        # Update user with Google profile info if missing
        await mongo.connect()
        await mongo.collection("users").update_one(
            {"_id": user["_id"]},
            {"$set": {
                "fullName": user.get("fullName") or user_info.get("name", ""),
                "profileImageBase64": user_info.get("picture"),
                "updatedAt": datetime.now(timezone.utc)
            }}
        )

    access_token = jwt_auth.create_access_token({
        "sub": str(user["_id"]), 
        "email": user["email"], 
        "fullName": user.get("fullName") or user_info.get("name", "")
    })
    frontend_url = get_frontend_url_from_state(state)
    response = RedirectResponse(f"{frontend_url}/auth/success?token={access_token}")
    response.set_cookie(
        key="accessToken",
        value=access_token,
        httponly=True,
        secure=settings.is_production,
        samesite="none" if settings.is_production else "lax",
        max_age=3600 * 24 * 7
    )
    return response


@router.get("/api/user/trips/latest")
@limiter.limit("20/minute")
async def get_latest_trip(
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")

    await mongo.connect()
    
    latest_trip = await mongo.collection("trips").find_one(
        {"userId": user_id}, sort=[("createdAt", -1)]
    )
    itinerary_id = latest_trip.get("itineraryId") if latest_trip else None

    itinerary_doc = None
    if itinerary_id:
        itinerary_doc = await mongo.collection("itineraries").find_one({"itineraryId": itinerary_id})

    if not itinerary_doc:
        itinerary_doc = await mongo.collection("itineraries").find_one(
            {"userId": user_id}, sort=[("updatedAt", -1)]
        )
        if itinerary_doc:
            itinerary_id = itinerary_doc.get("itineraryId")

    if not itinerary_doc:
        latest_tour = await mongo.collection("tours").find_one(
            {"userId": user_id, "aiItineraryId": {"$ne": None}}, sort=[("createdAt", -1)]
        )
        if latest_tour and latest_tour.get("aiItineraryId"):
            itinerary_id = latest_tour["aiItineraryId"]
            itinerary_doc = await mongo.collection("itineraries").find_one({"itineraryId": itinerary_id})

    if not itinerary_doc or not itinerary_doc.get("data") or not itinerary_id:
        return {}

    # Return the exact schema TripProvider expects
    return {
        "itineraryId": itinerary_id,
        "itinerary": itinerary_doc["data"].get("optimizedItinerary", {})
    }


@router.get("/api/user/profile")
@limiter.limit("30/minute")
async def get_user_profile(
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")

    await mongo.connect()
    
    # Convert string _id to ObjectId for MongoDB lookup
    try:
        from bson import ObjectId
        user = await mongo.collection("users").find_one({"_id": ObjectId(user_id)})
    except Exception as e:
        # If ObjectId conversion fails, try as string (fallback for edge cases)
        user = await mongo.collection("users").find_one({"_id": user_id})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile_image_value = user.get("profileImageBase64")
    profile_image_mime = user.get("profileImageMimeType")
    if profile_image_value and profile_image_mime and not profile_image_value.startswith("data:"):
        profile_image_value = f"data:{profile_image_mime};base64,{profile_image_value}"
    
    return {
        "email": user.get("email"),
        "fullName": user.get("fullName"),
        "bio": user.get("bio"),
        "profileImageBase64": profile_image_value,
        "profileImageMimeType": profile_image_mime,
    }


@router.put("/api/user/profile")
@limiter.limit("20/minute")
async def update_user_profile_endpoint(
    payload: ProfileUpdateRequest,
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    email = claims.get("email") or ""
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    await mongo.connect()
    try:
        from bson import ObjectId
        user = await mongo.collection("users").find_one({"_id": ObjectId(user_id)})
    except Exception:
        user = await mongo.collection("users").find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        await update_user_profile(email=email, full_name=payload.fullName, bio=payload.bio)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"ok": True}


@router.delete("/api/user/profile")
@limiter.limit("5/minute")
async def delete_user_profile(
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    email = claims.get("email") or ""
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    try:
        await delete_user(email=email)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"ok": True}


@router.post("/api/user/profile/photo")
@limiter.limit("10/minute")
async def upload_profile_photo(
    payload: ProfilePhotoRequest,
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")

    await mongo.connect()
    
    # Convert string _id to ObjectId for MongoDB lookup
    try:
        from bson import ObjectId
        user = await mongo.collection("users").find_one({"_id": ObjectId(user_id)})
        actual_user_id = ObjectId(user_id)
    except Exception as e:
        # If ObjectId conversion fails, try as string (fallback for edge cases)
        user = await mongo.collection("users").find_one({"_id": user_id})
        actual_user_id = user_id
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Compress image to prevent MongoDB Compass crashes with large strings
    from ..services.image_service import compress_base64_image
    
    try:
        compressed_b64, mime_type = compress_base64_image(payload.imageBase64)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Update user profile image
    await mongo.collection("users").update_one(
        {"_id": actual_user_id},
        {
            "$set": {
                "profileImageBase64": compressed_b64,
                "profileImageMimeType": mime_type,
                "updatedAt": datetime.now(timezone.utc)
            }
        }
    )

    return {"ok": True}


@router.post("/api/ai/generate-plan", response_model=GeneratePlanResponse)
@limiter.limit("10/minute")
async def ai_generate_plan(
    req: GeneratePlanRequest,
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")

    user_email = req.email or claims.get("email")
    if not user_email:
        raise HTTPException(status_code=400, detail="Email is required")
    full_name = (req.fullName or '').strip() or (user_email.split('@')[0] if user_email else 'Traveler')

    origin_district = await detect_district_async(req.origin)
    if not origin_district:
        raise HTTPException(
            status_code=400,
            detail="ExploreBD plans trips inside Bangladesh only. Please choose your origin from the suggestion list.",
        )
    destination_text = (req.destination or "").strip()
    if destination_text:
        destination_district = await detect_district_async(destination_text)
        if not destination_district:
            raise HTTPException(
                status_code=400,
                detail="ExploreBD plans trips inside Bangladesh only. Please choose your destination from the suggestion list.",
            )

    # Trust frontend fullName/email for the itinerary email greeting.
    # Backend uses user ID for caching and storage.
    form = {
        "origin": req.origin,
        "destination": req.destination,
        "startDate": req.startDate or '',
        "endDate": req.endDate or '',
        "numberOfDays": req.numberOfDays,
        "budget": req.budget,
        "transportMode": req.transportMode or 'Auto',
        "travelType": req.travelType or 'Solo',
        "numberOfPeople": 1,
        "preferences": req.preferences,
        "startArea": req.startArea or req.origin,
        "budgetTier": req.budgetTier or 'Auto',
        "budgetTiers": list(req.budgetTiers or []),
    }

    email = req.email or user_email
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")

    data = await generate_plan(user_id=user_id, email=email, full_name=full_name, form=form)
    return data


@router.post("/api/ai/chat", response_model=dict)
@limiter.limit("10/minute")
async def ai_chat(
    req: ChatRequest,
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")

    print(f"Chat request received: user_id={user_id}, itinerary_id={req.itineraryId}, question={req.question}")
    
    try:
        answer = await rag_answer(
            user_id=user_id,
            itinerary_id=req.itineraryId,
            question=req.question,
            history=[h.model_dump() for h in req.history] if req.history else None
        )
        print(f"Chat response generated: {answer[:100]}...")
        return {"answer": answer}
    except Exception as e:
        print(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process chat request")


@router.get("/api/ai/chat/history")
@limiter.limit("20/minute")
async def get_chat_history(
    request: Request,
    itineraryId: str,
    claims: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")

    await mongo.connect()
    
    # Fetch chat logs for the specific user and itinerary
    cursor = mongo.collection("chat_logs").find(
        {"userId": user_id, "itineraryId": itineraryId}
    ).sort("createdAt", 1)  # Sort ascending
    
    logs = await cursor.to_list(length=100)
    
    messages = []
    for log in logs:
        if "role" in log and "message" in log:
            messages.append({"type": log["role"], "content": log["message"]})
        elif "question" in log and "answer" in log:
            messages.append({"type": "user", "content": log["question"]})
            messages.append({"type": "assistant", "content": log["answer"]})
            
    return messages


@router.post("/api/ai/chat/stream")
@limiter.limit("10/minute")
async def ai_chat_stream(
    req: ChatRequest,
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")

    print(f"Chat stream request received: user_id={user_id}, itinerary_id={req.itineraryId}, question={req.question}")
    
    from fastapi.responses import StreamingResponse, JSONResponse
    from ..services.chat_service import prepare_rag_stream
    
    try:
        generator = await prepare_rag_stream(
            user_id=user_id,
            itinerary_id=req.itineraryId,
            question=req.question,
            history=[h.model_dump() for h in req.history] if req.history else None
        )
        origin = request.headers.get("origin", "")
        headers = {
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
        if origin:
            headers["Access-Control-Allow-Origin"] = origin
            headers["Access-Control-Allow-Credentials"] = "true"

        return StreamingResponse(
            generator, 
            media_type="text/event-stream",
            headers=headers
        )
    except Exception as e:
        print(f"Chat stream setup error: {str(e)}")
        return JSONResponse(status_code=500, content={"error": "Chat stream setup failed", "detail": str(e)})

@router.delete("/api/ai/chat/history")
@limiter.limit("10/minute")
async def delete_chat_history(
    request: Request,
    itineraryId: str,
    claims: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")

    await mongo.connect()
    result = await mongo.collection("chat_logs").delete_many(
        {"userId": user_id, "itineraryId": itineraryId}
    )
    
    return {"ok": True, "deletedCount": result.deleted_count}

@router.post("/api/share-video")
@limiter.limit("10/minute")
async def share_video(payload: ShareVideoRequest, request: Request) -> dict[str, Any]:
    url = payload.videoUrl.strip()
    if not is_valid_social_video_url(url):
        raise HTTPException(status_code=400, detail="Invalid or unsupported social media URL")

    user_id = None
    try:
        # Best-effort: store user if token is valid, but don't hard-fail sharing.
        claims = await get_current_user(request)
        user_id = _extract_user_id(claims)
    except Exception:
        user_id = None

    await mongo.connect()
    await mongo.collection("shared_videos").insert_one(
        {
            "userId": user_id,
            "videoUrl": url,
            "createdAt": datetime.now(timezone.utc),
        }
    )

    # Notify admin email if configured.
    if settings.NOTIFY_EMAIL:
        subject = "ExploreBD: shared trip link"
        await send_email(
            settings.NOTIFY_EMAIL,
            subject,
            f"A user shared a trip link:\n\n{url}\n\n(Stored in shared_videos collection.)",
        )

    return {"ok": True}



@router.get("/api/itineraries/{itinerary_id}")
async def get_itinerary(itinerary_id: str, claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    await mongo.connect()
    doc = await mongo.collection("itineraries").find_one({"itineraryId": itinerary_id})
    if not doc or not doc.get("data"):
        raise HTTPException(status_code=404, detail="Itinerary not found")
    data = doc["data"]
    data["itineraryId"] = itinerary_id
    return data


@router.post("/api/plan/matches")
@limiter.limit("60/minute")
async def plan_matches(
    req: PlanMatchesRequest,
    request: Request,
    claims: dict[str, Any] = Depends(get_current_user),
) -> Any:
    """All places that match the selected categories, nearest to the origin first."""
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    origin = resolve_origin(req.origin)
    if not origin or origin.get("lat") is None:
        raise HTTPException(
            status_code=400,
            detail="Choose your starting point from the suggestion list.",
        )
    return match_places(origin, req.preferences, req.budgetTiers, req.transportMode)


@router.get("/api/plan/nearby-destinations")
@limiter.limit("60/minute")
async def plan_nearby_destinations(
    request: Request,
    origin: str = "",
    budgetTiers: str = "",
    transportMode: str = "Auto",
    claims: dict[str, Any] = Depends(get_current_user),
) -> Any:
    """Nearby districts and upazilas for an origin, from the 64-district dataset."""
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    if not origin.strip():
        return {"origin": None, "items": []}
    result = nearby_destinations(origin, budget_tiers=budgetTiers, transport_mode=transportMode)
    if result is None:
        return {"origin": None, "items": []}
    return result


@router.get("/api/destinations/suggest")
async def destinations_suggest(origin: str, preferences: str = "", budget: float = 0, transportMode: str = "Auto", budgetTier: str = "Auto", claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    districts = suggest_destination_options(origin, preferences, budget, 0, transportMode, budgetTier)
    return {"destinations": [{"name": d["name"], "division": d["division"], "places": d["places"][:5], "distanceKm": d.get("distanceKm"), "estimatedTravelHours": d.get("estimatedTravelHours"), "suggestedDays": d.get("suggestedDays"), "costLevel": d.get("costLevel")} for d in districts]}


@router.post("/api/tours")
async def create_tour(req: dict[str, Any], claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    await mongo.connect()
    import uuid as _uuid
    from datetime import datetime, timezone
    tour_id = str(_uuid.uuid4())
    now = datetime.now(timezone.utc)
    doc = {
        "tourId": tour_id,
        "userId": user_id,
        "name": req.get("name") or "Untitled Tour",
        "origin": req.get("origin", ""),
        "destination": req.get("destination", ""),
        "startDate": req.get("startDate", ""),
        "endDate": req.get("endDate", ""),
        "budget": float(req.get("budget") or 0),
        "stops": req.get("stops") or [],
        "legs": req.get("legs") or [],
        "expenses": req.get("expenses") or [],
        "deposited": float(req.get("deposited") or 0),
        "aiItineraryId": req.get("aiItineraryId"),
        "aiPlan": req.get("aiPlan"),
        "startArea": req.get("startArea", ""),
        "packageTier": req.get("packageTier", ""),
        "transportMode": req.get("transportMode", ""),
        "transportClass": req.get("transportClass", ""),
        "selectedHotel": req.get("selectedHotel"),
        "hotels": req.get("hotels") or [],
        "routes": req.get("routes") or [],
        "days": req.get("days") or [],
        "travelType": req.get("travelType", ""),
        "numberOfPeople": req.get("numberOfPeople") or 1,
        "createdAt": now,
        "updatedAt": now,
    }
    await mongo.collection("tours").insert_one(doc)
    return {"tourId": tour_id}


@router.get("/api/tours")
async def list_tours(claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    await mongo.connect()
    cursor = mongo.collection("tours").find({"userId": user_id}).sort("createdAt", -1)
    items = []
    async for doc in cursor:
        ai_plan = doc.get("aiPlan")
        ai_itin = doc.get("aiItineraryId")
        items.append({
            "tourId": doc.get("tourId"),
            "name": doc.get("name"),
            "kind": "generated" if (ai_itin or ai_plan) else "custom",
            "origin": doc.get("origin"),
            "destination": doc.get("destination"),
            "startDate": doc.get("startDate"),
            "endDate": doc.get("endDate"),
            "budget": doc.get("budget", 0),
            "deposited": doc.get("deposited", 0),
            "createdAt": doc.get("createdAt"),
        })
    return {"tours": items}


@router.get("/api/tours/{tour_id}")
async def get_tour(tour_id: str, claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    await mongo.connect()
    doc = await mongo.collection("tours").find_one({"tourId": tour_id, "userId": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Tour not found")
    doc.pop("_id", None)
    return doc


@router.put("/api/tours/{tour_id}")
async def update_tour(tour_id: str, req: dict[str, Any], claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    await mongo.connect()
    from datetime import datetime, timezone
    update = {"updatedAt": datetime.now(timezone.utc)}
    for field in ["name", "origin", "destination", "startDate", "endDate", "budget", "stops", "legs", "expenses", "deposited", "aiItineraryId", "aiPlan", "startArea", "packageTier", "transportMode", "transportClass", "selectedHotel", "hotels", "routes", "numberOfPeople", "days", "travelType"]:
        if field in req:
            update[field] = req[field]
    res = await mongo.collection("tours").update_one({"tourId": tour_id, "userId": user_id}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Tour not found")
    return {"ok": True}


@router.delete("/api/tours/{tour_id}")
async def delete_tour(tour_id: str, claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    await mongo.connect()
    res = await mongo.collection("tours").delete_one({"tourId": tour_id, "userId": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Tour not found")
    return {"ok": True}


@router.get("/api/geocode")
async def geocode(q: str, claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    from ..data.bangladesh import district_coords
    resolved = resolve_origin(q)
    if resolved and resolved.get("lat") is not None and resolved.get("lng") is not None:
        return {
            "lat": float(resolved["lat"]),
            "lng": float(resolved["lng"]),
            "name": resolved.get("label") or q,
        }
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": q + ", Bangladesh", "format": "json", "limit": 1},
                headers={"User-Agent": "ExploreBD/1.0"},
            )
            if r.status_code == 200:
                data = r.json()
                if data:
                    return {"lat": float(data[0]["lat"]), "lng": float(data[0]["lon"]), "name": data[0].get("display_name")}
    except Exception:
        pass
    dd = detect_district(q)
    if dd:
        dc = district_coords(dd["name"]) or {}
        if dc.get("lat") is not None and dc.get("lon") is not None:
            return {"lat": float(dc["lat"]), "lng": float(dc["lon"]), "name": f"{dd['name']}, Bangladesh"}
    return {"lat": None, "lng": None}


@router.get("/api/weather")
async def weather(location: str, claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    from ..core.config import settings
    import httpx
    if not settings.OPENWEATHER_API_KEY:
        return {"available": False, "text": ""}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": f"{location},BD", "appid": settings.OPENWEATHER_API_KEY, "units": "metric"},
            )
            if r.status_code == 200:
                d = r.json()
                temp = d.get("main", {}).get("temp")
                cond = d.get("weather", [{}])[0].get("description", "")
                return {"available": True, "temp": temp, "condition": cond, "text": f"{location}: {cond}, {temp}°C"}
    except Exception:
        pass
    return {"available": False, "text": f"Weather data unavailable for {location}."}


@router.get("/api/nearby")
async def nearby(lat: float, lon: float, radius: int = 2000, claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    import httpx
    query = f"""
    [out:json][timeout:15];
    (
      node(around:{radius},{lat},{lon})["amenity"~"restaurant|cafe|fast_food|atm|hospital|pharmacy|bank"];
    );
    out body 40;
    """
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post("https://overpass-api.de/api/interpreter", data={"data": query}, headers={"User-Agent": "ExploreBD/1.0"})
            if r.status_code == 200:
                data = r.json()
                items = []
                for el in data.get("elements", []):
                    tags = el.get("tags", {})
                    name = tags.get("name")
                    if not name:
                        continue
                    items.append({
                        "name": name,
                        "type": tags.get("amenity"),
                        "lat": el.get("lat"),
                        "lon": el.get("lon"),
                    })
                return {"places": items}
    except Exception:
        pass
    return {"places": []}


@router.get("/api/nearby-essentials")
async def nearby_essentials(lat: float, lon: float, radius: int = 3000, claims: dict[str, Any] = Depends(get_current_user)) -> Any:
    """Nearby hospitals, fire services and restaurants from OpenStreetMap.

    Returns live locations with Google Maps links. Phone numbers come from OSM
    tags when present, otherwise from the local verified dataset.
    """
    user_id = _extract_user_id(claims)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user token")
    import httpx
    import urllib.parse
    from ..data.emergency_contacts import local_contacts_for

    query = f"""
    [out:json][timeout:20];
    (
      node(around:{radius},{lat},{lon})["amenity"~"hospital|clinic|fire_station|police|restaurant|cafe|fast_food|hotel"];
      way(around:{radius},{lat},{lon})["amenity"~"hospital|clinic|fire_station|police|restaurant|cafe|fast_food|hotel"];
      node(around:{radius},{lat},{lon})["tourism"~"hotel|guest_house|motel|hostel|resort"];
      way(around:{radius},{lat},{lon})["tourism"~"hotel|guest_house|motel|hostel|resort"];
    );
    out center 60;
    """
    items = {"hospital": [], "fire": [], "police": [], "restaurant": [], "hotel": []}
    overpass_urls = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
    ]
    data = None
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            for overpass_url in overpass_urls:
                try:
                    r = await client.post(overpass_url, data={"data": query}, headers={"User-Agent": "ExploreBD/1.0"})
                    if r.status_code == 200:
                        data = r.json()
                        if data.get("elements"):
                            break
                except Exception:
                    continue
        if data:
                for el in data.get("elements", []):
                    tags = el.get("tags", {}) or {}
                    name = tags.get("name")
                    if not name:
                        continue
                    amenity = tags.get("amenity", "")
                    tourism = tags.get("tourism", "")
                    elat = el.get("lat") or (el.get("center") or {}).get("lat")
                    elon = el.get("lon") or (el.get("center") or {}).get("lon")
                    # Phone numbers must come from the local verified dataset only;
                    # never use live OSM phone tags.
                    phone = None
                    maps_link = "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(f"{name}")
                    if elat and elon:
                        maps_link = f"https://www.google.com/maps/search/?api=1&query={elat},{elon}"
                    entry = {
                        "name": name,
                        "type": amenity,
                        "lat": elat,
                        "lon": elon,
                        "phone": phone,
                        "address": tags.get("addr:full") or tags.get("addr:street"),
                        "mapsLink": maps_link,
                    }
                    if amenity in ("hospital", "clinic"):
                        items["hospital"].append(entry)
                    elif amenity == "fire_station":
                        items["fire"].append(entry)
                    elif amenity == "police":
                        items["police"].append(entry)
                    elif amenity == "hotel" or tourism in ("hotel", "guest_house", "motel", "hostel", "resort"):
                        items["hotel"].append(entry)
                    elif amenity in ("restaurant", "cafe", "fast_food"):
                        items["restaurant"].append(entry)
    except Exception:
        pass

    # Fill missing data from the destination-matched local verified dataset only.
    local = local_contacts_for(lat, lon)
    if not items["hospital"]:
        for c in local.get("hospitals", []):
            items["hospital"].append({
                "name": c["name"],
                "type": "hospital",
                "lat": None,
                "lon": None,
                "phone": c["phone"],
                "address": c["city"],
                "mapsLink": "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(f"{c['name']} {c['city']}"),
                "fromLocalDataset": True,
            })
    if not items["fire"]:
        items["fire"].append({
            "name": "Fire Service (National)",
            "type": "fire_station",
            "lat": None,
            "lon": None,
            "phone": local["emergency"]["fire_service"],
            "address": "Bangladesh",
            "mapsLink": "https://www.google.com/maps/search/?api=1&query=fire+station+nearby",
            "fromLocalDataset": True,
        })
    if not items["police"]:
        items["police"].append({
            "name": "Police (National Emergency)",
            "type": "police",
            "lat": None,
            "lon": None,
            "phone": local["emergency"]["police"],
            "address": "Bangladesh",
            "mapsLink": "https://www.google.com/maps/search/?api=1&query=police+station+nearby",
            "fromLocalDataset": True,
        })
    if not items["hotel"]:
        for c in local.get("hotels", []):
            items["hotel"].append({
                "name": c["name"],
                "type": "hotel",
                "lat": None,
                "lon": None,
                "phone": c["phone"],
                "address": c["city"],
                "mapsLink": "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(f"{c['name']} {c['city']}"),
                "fromLocalDataset": True,
            })
    if not items["restaurant"]:
        for c in local.get("restaurants", []):
            items["restaurant"].append({
                "name": c["name"],
                "type": "restaurant",
                "lat": None,
                "lon": None,
                "phone": c["phone"],
                "address": c["city"],
                "mapsLink": "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(f"{c['name']} {c['city']}"),
                "fromLocalDataset": True,
            })

    return {
        "hospitals": items["hospital"][:12],
        "fireServices": items["fire"][:12],
        "policeStations": items["police"][:12],
        "hotels": items["hotel"][:12],
        "restaurants": items["restaurant"][:12],
        "emergencyNumbers": local["emergency"],
        "googleMapsApiKeyAvailable": bool(settings.GOOGLE_MAPS_API_KEY),
    }
