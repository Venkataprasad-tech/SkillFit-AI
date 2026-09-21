import {
  BrowserRouter,
  Routes,
  Route,
} from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";

import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import SignupPage from "./pages/SignupPage";
import AdminLogin from "./pages/AdminLogin";

import ProtectedRoute from "./components/common/ProtectedRoute";


const CandidateHome = () => (
  <h1>Candidate Dashboard</h1>
);


const AdminHome = () => (
  <h1>Admin Dashboard</h1>
);


function App() {
  return (
    <BrowserRouter>

      <AuthProvider>

        <Routes>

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

          <Route
            path="/admin/login"
            element={<AdminLogin />}
          />


          <Route
            path="/candidate"
            element={
              <ProtectedRoute
                allowedUserType="candidate"
              >
                <CandidateHome />
              </ProtectedRoute>
            }
          />


          <Route
            path="/admin"
            element={
              <ProtectedRoute
                allowedUserType="admin"
              >
                <AdminHome />
              </ProtectedRoute>
            }
          />

        </Routes>

      </AuthProvider>

    </BrowserRouter>
  );
}


export default App;