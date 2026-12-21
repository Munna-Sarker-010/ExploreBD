import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import HomePage from './pages/HomePage.jsx'
import ExploreBangladesh from './components/ExploreBangladesh.jsx'
import DistrictPage from './pages/DistrictPage.jsx'
import ExploreDetailPage from './pages/ExploreDetailPage.jsx'
import PlanPage from './pages/PlanPage.jsx'
import TourDashboard from './pages/TourDashboard.jsx'
import TripsPage from './pages/TripsPage.jsx'
import SignupPage from './pages/SignupPage.jsx'
import OAuthCallback from './pages/OAuthCallback.jsx'
import { ThemeProvider } from './state/theme/ThemeProvider.jsx'
import { AuthProvider } from './state/auth/AuthProvider.jsx'
import { TripProvider } from './state/trip/TripProvider.jsx'
import AppShell from './ui/AppShell.jsx'
import ErrorBoundary from './components/ErrorBoundary.jsx'

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <TripProvider>
          <BrowserRouter>
            <ErrorBoundary>
              <AppShell>
              <Routes>
                <Route path="/" element={<HomePage />} />
                <Route path="/explore" element={<ExploreBangladesh />} />
                <Route path="/explore/district/:slug" element={<DistrictPage />} />
                <Route path="/explore/place/:slug" element={<ExploreDetailPage kind="place" />} />
                <Route path="/explore/station/:slug" element={<ExploreDetailPage kind="station" />} />
                <Route path="/plan" element={<PlanPage />} />
                <Route path="/tours" element={<Navigate to="/trips/custom" replace />} />
                <Route path="/created-trips/:id" element={<TourDashboard />} />
                <Route path="/trips" element={<TripsPage mode="landing" />} />
                <Route path="/trips/saved" element={<TripsPage mode="saved" />} />
                <Route path="/trips/custom" element={<TripsPage mode="custom" />} />
                <Route path="/signup" element={<SignupPage />} />
                <Route path="/auth/success" element={<OAuthCallback />} />
              </Routes>
            </AppShell>
            </ErrorBoundary>
          </BrowserRouter>
        </TripProvider>
      </AuthProvider>
    </ThemeProvider>
  )
}