
import {
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import LandingPage from "../pages/LandingPage";
import LoginPage from "../pages/LoginPage";
import SignupPage from "../pages/SignupPage";
import GoogleCallback from "../pages/GoogleCallback";
import AdminLogin from "../pages/AdminLogin";
import AdminSignup from "../pages/AdminSignup";
import InterviewPage from "../pages/InterviewPage";
import InterviewRoomPage from "../pages/InterviewRoomPage";
import CandidateProfile from "../pages/CandidateProfile";
import InterviewFinishPage from "../pages/InterviewFinishPage";
import AdminDashboard from "../pages/AdminDashboard";
import CandidateResults from "../pages/CandidateResults";

import ProtectedRoute from "../components/common/ProtectedRoute";

function AppRoutes() {
  return (
    <Routes>
      {/* =========================================
          PUBLIC ROUTES
          ========================================= */}

      <Route
        path="/"
        element={<LandingPage />}
      />

      <Route
        path="/login"
        element={<LoginPage />}
      />

      <Route
        path="/signup"
        element={<SignupPage />}
      />

      {/* Google OAuth callback */}
      <Route
        path="/auth/google/callback"
        element={<GoogleCallback />}
      />

      {/* Admin login */}
      <Route
        path="/admin/login"
        element={<AdminLogin />}
      />
      <Route
        path="/admin/signup"
        element={<AdminSignup />}
      />
      <Route
        path="/admin"
        element={
          <ProtectedRoute allowedUserType="admin">
            <AdminDashboard />
          </ProtectedRoute>
        }
      />

      {/* =========================================
          PROTECTED CANDIDATE ROUTES
          ========================================= */}

      <Route
        path="/interview"
        element={
          <ProtectedRoute>
            <InterviewPage />
          </ProtectedRoute>
        }
      />

      <Route
        path="/interview/room"
        element={
          <ProtectedRoute>
            <InterviewRoomPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/interview/finish"
        element={
          <ProtectedRoute allowedUserType="candidate">
            <InterviewFinishPage />
          </ProtectedRoute>
        }
      />

      <Route
        path="/candidate/profile"
        element={
          <ProtectedRoute>
            <CandidateProfile />
          </ProtectedRoute>
        }
      />
      <Route path="/candidate/results" element={<ProtectedRoute allowedUserType="candidate"><CandidateResults /></ProtectedRoute>} />
      <Route path="/candidate/results/:interviewId" element={<ProtectedRoute allowedUserType="candidate"><CandidateResults /></ProtectedRoute>} />

      <Route
        path="/candidate/interview"
        element={
          <ProtectedRoute>
            <InterviewPage />
          </ProtectedRoute>
        }
      />

      {/* Backward compatibility */}
      <Route
        path="/candidate"
        element={
          <Navigate
            to="/interview"
            replace
          />
        }
      />

      {/* =========================================
          FALLBACK ROUTE
          ========================================= */}

      <Route
        path="*"
        element={
          <Navigate
            to="/"
            replace
          />
        }
      />
    </Routes>
  );
}

export default AppRoutes;
