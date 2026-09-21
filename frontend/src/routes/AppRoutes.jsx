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
import InterviewPage from "../pages/InterviewPage";


import ProtectedRoute from "../components/common/ProtectedRoute";


function AppRoutes() {
  return (
    <Routes>

      {/* =========================================
          PUBLIC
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

      <Route
        path="/admin/login"
        element={<AdminLogin />}
      />


      {/* =========================================
          PROTECTED CANDIDATE
          ========================================= */}

      <Route
        path="/interview"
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


      <Route
        path="/candidate/interview"
        element={
          <ProtectedRoute>
            <InterviewPage />
          </ProtectedRoute>
        }
      />


      {/* =========================================
          FALLBACK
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