
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";

import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import SignupPage from "./pages/SignupPage";
import AdminLogin from "./pages/AdminLogin";
import CandidateProfile from "./pages/CandidateProfile";
import InterviewPage from "./pages/InterviewPage";
import InterviewRoomPage from "./pages/InterviewRoomPage";

import ProtectedRoute from "./components/common/ProtectedRoute";

const AdminHome = () => (
  <h1>Admin Dashboard</h1>
);

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Public pages */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/admin/login" element={<AdminLogin />} />

          {/* Candidate profile */}
          <Route
            path="/candidate"
            element={
              <ProtectedRoute allowedUserType="candidate">
                <CandidateProfile />
              </ProtectedRoute>
            }
          />

          {/* Interview preparation and device checks */}
          <Route
            path="/interview"
            element={
              <ProtectedRoute allowedUserType="candidate">
                <InterviewPage />
              </ProtectedRoute>
            }
          />

          {/* Separate AI interview room */}
          <Route
            path="/interview/room"
            element={
              <ProtectedRoute allowedUserType="candidate">
                <InterviewRoomPage />
              </ProtectedRoute>
            }
          />

          {/* Admin dashboard */}
          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedUserType="admin">
                <AdminHome />
              </ProtectedRoute>
            }
          />

          {/* Unknown routes */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
