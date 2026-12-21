# ExploreBD

**ExploreBD** is an AI-powered travel planning web application focused on exploring Bangladesh. It generates personalized day-wise itineraries using weather, transport, budget (including BDT), and local insights, paired with an interactive AI travel assistant.

## Project Structure

```text
ExploreBD/
├── client/          # React + Vite frontend
│   ├── public/
│   │   └── logo.png # 1:1 ExploreBD logo (also used as favicon)
│   └── src/
└── server/          # FastAPI + Python backend
    └── app/
        ├── api/
        ├── core/
        ├── db/
        ├── schemas/
        └── services/
```

## Features

- AI-powered itinerary generation for Bangladesh (all 64 districts)
- Built-in directory of real tourist places, every railway station, all airports and district bus terminals
- Explore BD section: browse all districts with photos, history, best time and how-to-go details for tourist spots (text from Wikipedia/Wikidata, photos from Wikimedia Commons with credits)
- Smart destination & local attraction recommendations
- Live weather forecasting integration
- AI travel assistant chatbot (ExploreBD Assistant) with currency awareness (`BDT` / `৳` default, `USD`, etc.)
- User authentication (Email/Password + Google OAuth)
- Shareable travel plans
- Light / Dark / System theme support
- FastAPI REST API + MongoDB database

## Tech Stack

- **Frontend (`client/`):** React, Vite, Tailwind CSS, Framer Motion, React Router, Axios
- **Backend (`server/`):** Python, FastAPI, Uvicorn, MongoDB, Gemini AI, Groq, SerpAPI, OpenWeather API

## Local Setup

### 1. Backend (`server/`)

```bash
cd server
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a `server/.env` file with your own keys:

```env
ENVIRONMENT=development

# MongoDB
MONGODB_URI=your_mongodb_uri
MONGODB_DBNAME=explorebd

# URLs
BASE_URL=http://127.0.0.1:8000
FRONTEND_URLS=http://localhost:5173

# AI & Search Providers
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key
SERPAPI_KEY=your_serpapi_key
TAVILY_API_KEY=your_tavily_api_key
SERPER_API_KEY=your_serper_api_key

# Weather
OPENWEATHER_API_KEY=your_openweather_api_key

# Auth / Google OAuth (optional)
JWT_SECRET_KEY=change-this-secret
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

# Email (SMTP or Brevo, optional in development)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_smtp_user
SMTP_PASSWORD=your_smtp_password
EMAIL_FROM=your_sender_email
SENDER_NAME=ExploreBD
BREVO_API_KEY=your_brevo_api_key
NOTIFY_EMAIL=
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

### 2. Frontend (`client/`)

In a separate terminal:

```bash
cd client
npm install
```

Configure `client/.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

## License

All rights reserved.
