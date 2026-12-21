import { useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../state/auth/AuthProvider.jsx'

export default function OAuthCallback() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { signInWithCustomToken } = useAuth()
  const handledRef = useRef(false)

  useEffect(() => {
    if (handledRef.current) return
    handledRef.current = true

    const token = searchParams.get('token') || searchParams.get('accessToken')
    const error = searchParams.get('error')

    if (error) {
      console.error('OAuth callback error:', error)
      navigate('/?error=auth_failed', { replace: true })
      return
    }

    if (token) {
      signInWithCustomToken(token)
        .then(() => {
          navigate('/', { replace: true })
        })
        .catch((error) => {
          console.error('Token sign in error:', error)
          navigate('/?error=auth_failed', { replace: true })
        })
    } else {
      navigate('/?error=no_token', { replace: true })
    }
  }, [searchParams, navigate, signInWithCustomToken])

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-emerald-950 via-green-900 to-emerald-900">
      <div className="text-white text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white mx-auto mb-4"></div>
        <p>Completing sign in...</p>
      </div>
    </div>
  )
}
