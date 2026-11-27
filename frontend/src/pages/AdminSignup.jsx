import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Fingerprint,
  LockKeyhole,
  Mail,
  ShieldCheck,
  UserRound,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  adminSignup,
  adminSignupAvailability,
} from "../services/authService";
import "../styles/auth.css";
import "../styles/global.css";

const AdminSignup = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [available, setAvailable] = useState(null);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    confirm_password: "",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    adminSignupAvailability()
      .then((isAvailable) => {
        if (active) setAvailable(isAvailable);
      })
      .catch((requestError) => {
        if (active) {
          setError(
            requestError?.response?.data?.detail ||
              "Unable to check administrator registration."
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  if (available === false) {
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
        </header>
        <section className="auth-shell admin-auth-shell">
          <div className="auth-card admin-auth-card">
            <aside className="auth-card__visual">
              <div className="auth-card__eyebrow">
                <ShieldCheck size={14} />
                ADMINISTRATOR ACCESS
              </div>
              <h1>Registration is closed.</h1>
              <p>
                The initial administrator account has already been created.
                Ask an existing administrator to provision any additional
                access.
              </p>
            </aside>
            <section className="auth-form-panel">
              <div className="auth-form-header">
                <span className="auth-form-kicker">SECURE WORKSPACE</span>
                <h2>Admin signup unavailable</h2>
                <p>{error || "Admin accounts are bootstrap-only."}</p>
              </div>
              <Link className="auth-primary-button admin-auth-link" to="/admin/login">
                Return to admin sign in
              </Link>
            </section>
          </div>
        </section>
      </main>
    );
  }

  if (available === null && error) {
    return (
      <main className="auth-page admin-auth-page">
        <section className="auth-shell admin-auth-shell">
          <div className="auth-card admin-auth-card">
            <section className="auth-form-panel">
              <div className="auth-form-header">
                <h2>Unable to check registration</h2>
                <p role="alert">{error}</p>
              </div>
              <Link className="auth-primary-button admin-auth-link" to="/admin/login">
                Return to admin sign in
              </Link>
            </section>
          </div>
        </section>
      </main>
    );
  }

  if (available === null) {
    return (
      <main className="auth-page admin-auth-page">
        <div className="auth-form-header">
          <h2>Checking administrator registration…</h2>
        </div>
      </main>
    );
  }

  const handleChange = (event) => {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
    setError("");
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    if (form.password.length < 12) {
      setError("Use a password with at least 12 characters.");
      return;
    }
    if (form.password !== form.confirm_password) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);
    try {
      const tokens = await adminSignup({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        password: form.password,
      });
      await login(tokens, "admin");
      navigate("/admin", { replace: true });
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          requestError.message ||
          "Unable to create the administrator account."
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
          First administrator setup
        </div>
      </header>
      <section className="auth-shell admin-auth-shell">
        <div className="auth-card admin-auth-card">
          <aside className="auth-card__visual">
            <div className="auth-card__eyebrow">
              <ShieldCheck size={14} />
              INITIAL ADMINISTRATOR
            </div>
            <h1>
              Set up your
              <span> hiring workspace.</span>
            </h1>
            <p>
              This one-time signup secures the first administrator account.
              Further public registration will be disabled.
            </p>
          </aside>
          <section className="auth-form-panel">
            <div className="auth-form-header">
              <span className="auth-form-kicker">BOOTSTRAP SIGN UP</span>
              <h2>Create administrator account</h2>
              <p>Use your work email and a strong password.</p>
            </div>
            {error && <div className="auth-error" role="alert">{error}</div>}
            <form className="auth-form" onSubmit={handleSubmit}>
              <div className="auth-input-group">
                <label htmlFor="admin-name">Full name</label>
                <div className="auth-input">
                  <UserRound size={18} />
                  <input
                    id="admin-name"
                    name="full_name"
                    value={form.full_name}
                    onChange={handleChange}
                    autoComplete="name"
                    minLength={2}
                    maxLength={255}
                    required
                  />
                </div>
              </div>
              <div className="auth-input-group">
                <label htmlFor="admin-signup-email">Email address</label>
                <div className="auth-input">
                  <Mail size={18} />
                  <input
                    id="admin-signup-email"
                    name="email"
                    type="email"
                    value={form.email}
                    onChange={handleChange}
                    autoComplete="email"
                    required
                  />
                </div>
              </div>
              <div className="auth-input-group">
                <label htmlFor="admin-signup-password">Password</label>
                <div className="auth-input">
                  <LockKeyhole size={18} />
                  <input
                    id="admin-signup-password"
                    name="password"
                    type="password"
                    value={form.password}
                    onChange={handleChange}
                    autoComplete="new-password"
                    minLength={12}
                    maxLength={128}
                    required
                  />
                </div>
              </div>
              <div className="auth-input-group">
                <label htmlFor="admin-confirm-password">
                  Confirm password
                </label>
                <div className="auth-input">
                  <LockKeyhole size={18} />
                  <input
                    id="admin-confirm-password"
                    name="confirm_password"
                    type="password"
                    value={form.confirm_password}
                    onChange={handleChange}
                    autoComplete="new-password"
                    minLength={12}
                    maxLength={128}
                    required
                  />
                </div>
              </div>
              <button
                type="submit"
                className="auth-primary-button"
                disabled={loading}
              >
                {loading ? "Creating account…" : "Create admin account"}
              </button>
            </form>
            <p className="auth-footer-link">
              Already set up? <Link to="/admin/login">Sign in</Link>
            </p>
          </section>
        </div>
      </section>
    </main>
  );
};

export default AdminSignup;
