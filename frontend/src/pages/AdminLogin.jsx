import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Fingerprint, LockKeyhole, Mail, ShieldCheck } from "lucide-react";

import {
  adminLogin,
  adminSignupAvailability,
} from "../services/authService";
import { useAuth } from "../context/AuthContext";
import "../styles/auth.css";
import "../styles/global.css";


const AdminLogin = () => {
  const navigate = useNavigate();

  const { login } = useAuth();

  const [form, setForm] = useState({
    email: "",
    password: "",
  });

  const [error, setError] = useState("");
  const [signupAvailable, setSignupAvailable] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    adminSignupAvailability()
      .then((available) => {
        if (active) setSignupAvailable(available);
      })
      .catch(() => {
        if (active) setSignupAvailable(false);
      });
    return () => {
      active = false;
    };
  }, []);


  const handleChange = (event) => {
    setForm({
      ...form,
      [event.target.name]: event.target.value,
    });
  };


  const handleSubmit = async (event) => {
    event.preventDefault();

    setError("");
    setLoading(true);

    try {
      const tokens = await adminLogin(form);

      await login(tokens, "admin");

      navigate("/admin", { replace: true });
    } catch (error) {
      setError(
        error.response?.data?.detail ||
        "Admin login failed"
      );
    } finally {
      setLoading(false);
    }
  };


  return (
    <main className="auth-page admin-auth-page">
      <header className="auth-header">
        <Link to="/" className="auth-brand">
          <div className="auth-brand__mark">
            <div className="auth-brand__mark-inner">
              <Fingerprint size={21} />
            </div>
          </div>
          <div>
            <div className="auth-brand__name">
              Skill<span>Fit</span> AI
            </div>
            <div className="auth-brand__tagline">
              Smart Workforce Assessment
            </div>
          </div>
        </Link>
        <div className="auth-status">
          <span className="auth-status__dot" />
          Recruiter Workspace
        </div>
      </header>

      <section className="auth-shell admin-auth-shell">
        <div className="auth-card admin-auth-card">
          <aside className="auth-card__visual">
            <div className="auth-card__eyebrow">
              <ShieldCheck size={14} />
              ADMINISTRATOR ACCESS
            </div>
            <h1>
              Manage hiring
              <span> with confidence.</span>
            </h1>
            <p>
              Secure access to the SkillFit AI recruitment workspace.
            </p>
          </aside>

          <section className="auth-form-panel">
            <div className="auth-form-header">
              <span className="auth-form-kicker">RECRUITER SIGN IN</span>
              <h2>Administrator login</h2>
              <p>Enter your administrator credentials to continue.</p>
            </div>

            {error && (
              <div className="auth-error" role="alert">
                {error}
              </div>
            )}

            <form className="auth-form" onSubmit={handleSubmit}>
              <div className="auth-input-group">
                <label htmlFor="admin-email">Email address</label>
                <div className="auth-input">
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

              <div className="auth-input-group">
                <label htmlFor="admin-password">Password</label>
                <div className="auth-input">
                  <LockKeyhole size={18} />
                  <input
                    id="admin-password"
                    name="password"
                    type="password"
                    placeholder="Enter your password"
                    value={form.password}
                    onChange={handleChange}
                    autoComplete="current-password"
                    required
                  />
                </div>
              </div>

              <button type="submit" className="auth-primary-button" disabled={loading}>
                {loading ? "Signing in…" : "Sign in"}
              </button>
            </form>
            {signupAvailable && (
              <p className="auth-footer-link">
                First time here? <Link to="/admin/signup">Create the admin account</Link>
              </p>
            )}
          </section>
        </div>
      </section>
    </main>
  );
};


export default AdminLogin;