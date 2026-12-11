import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Mail, ShieldCheck, UserPlus } from "lucide-react";

import {
  adminLogin,
  adminSignupStatus,
} from "../services/authService";
import { useAuth } from "../context/AuthContext";
import {
  AuthHeader,
  LoginVisual,
  PasswordField,
} from "../components/auth/AdminAuthParts";
import "../styles/global.css";
import "../styles/AdminAuth.css";

const AdminLogin = () => {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [form, setForm] = useState({
    email: "",
    password: "",
  });
  const [error, setError] = useState("");
  const [signup, setSignup] = useState({ available: false, requires_key: false });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    adminSignupStatus()
      .then((data) => {
        if (active) {
          setSignup({
            available: Boolean(data?.available),
            requires_key: Boolean(data?.requires_key),
          });
        }
      })
      .catch(() => {
        if (active) setSignup({ available: false, requires_key: false });
      });
    return () => {
      active = false;
    };
  }, []);

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
    setError("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const tokens = await adminLogin({
        email: form.email.trim(),
        password: form.password,
      });
      await login(tokens, "admin");
      navigate("/admin", { replace: true });
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          requestError?.message ||
          "Admin login failed"
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="aa-page">
      <AuthHeader status="Administrator sign in" />

      <section className="aa-shell">
        <div className="aa-card aa-card--login">
          {/* LEFT: icons + illustration */}
          <LoginVisual />

          {/* RIGHT: form */}
          <section className="aa-panel">
            <span className="aa-kicker">RECRUITER SIGN IN</span>
            <h2>Administrator login</h2>
            <p className="aa-panel__lead">
              Enter your administrator credentials to continue.
            </p>

            {error && (
              <div className="aa-error" role="alert">
                {error}
              </div>
            )}

            <form className="aa-form" onSubmit={handleSubmit}>
              <div className="aa-field">
                <label htmlFor="admin-email">Email address</label>
                <div className="aa-input">
                  <Mail size={18} />
                  <input
                    id="admin-email"
                    name="email"
                    type="email"
                    placeholder="admin@company.com"
                    value={form.email}
                    onChange={handleChange}
                    autoComplete="email"
                    required
                  />
                </div>
              </div>

              <PasswordField
                id="admin-password"
                name="password"
                label="Password"
                placeholder="Enter your password"
                value={form.password}
                onChange={handleChange}
                autoComplete="current-password"
              />

              <button type="submit" className="aa-button" disabled={loading}>
                {loading ? "Signing in…" : "Sign in"}
                {!loading && <ArrowRight size={18} />}
              </button>
            </form>

            <div className="aa-secure">
              <ShieldCheck size={14} />
              Protected recruiter workspace
            </div>

            {signup.available ? (
              <>
                <div className="aa-divider">
                  <span>New administrator?</span>
                </div>

                <Link to="/admin/signup" className="aa-button aa-button--ghost">
                  <UserPlus size={18} />
                  Create admin account
                </Link>

                <p className="aa-hint">
                  {signup.requires_key
                    ? "You will need the admin registration key from your administrator."
                    : "First-time setup is available. Create the initial administrator."}
                </p>
              </>
            ) : (
              <p className="aa-hint">
                Need access? Ask an existing administrator to create your
                account.
              </p>
            )}
          </section>
        </div>
      </section>
    </main>
  );
};

export default AdminLogin;