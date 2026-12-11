import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Mail, ShieldCheck, UserRound } from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  adminSignup,
  adminSignupStatus,
} from "../services/authService";
import {
  AuthHeader,
  PasswordField,
  SignupVisual,
} from "../components/auth/AdminAuthParts";
import "../styles/global.css";
import "../styles/AdminAuth.css";

// Cosmetic strength hint only; the real rules are enforced in handleSubmit.
const getStrength = (password) => {
  let score = 0;
  if (password.length >= 12) score += 1;
  if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1;
  if (/\d/.test(password)) score += 1;
  if (/[^A-Za-z0-9]/.test(password)) score += 1;
  return password ? Math.max(1, score) : 0;
};

const STRENGTH_LABELS = ["", "Weak", "Fair", "Good", "Strong"];

const AdminSignup = () => {
  const navigate = useNavigate();
  const { login } = useAuth();

  // null = still checking, otherwise { available, requires_key }
  const [status, setStatus] = useState(null);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    confirm_password: "",
    registration_key: "",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    adminSignupStatus()
      .then((data) => {
        if (active) setStatus(data);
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

  /* ---------- Registration closed (no key configured) ---------- */
  if (status && status.available === false) {
    return (
      <main className="aa-page">
        <AuthHeader status="Registration closed" />
        <section className="aa-shell">
          <div className="aa-card aa-card--signup">
            <section className="aa-panel">
              <span className="aa-kicker">SECURE WORKSPACE</span>
              <h2>Admin signup unavailable</h2>
              <p className="aa-panel__lead">
                {error || "Admin accounts are provisioned by an existing administrator."}
              </p>
              <Link className="aa-button" to="/admin/login">
                Return to admin sign in
                <ArrowRight size={18} />
              </Link>
            </section>
            <SignupVisual
              eyebrow="ADMINISTRATOR ACCESS"
              title="Registration"
              highlight=" is closed."
              text="The initial administrator account has already been created. Ask an existing administrator to provision any additional access."
            />
          </div>
        </section>
      </main>
    );
  }

  /* ---------- Could not reach the server ---------- */
  if (status === null && error) {
    return (
      <main className="aa-page">
        <AuthHeader status="Recruiter Workspace" />
        <section className="aa-shell">
          <div className="aa-card aa-card--single">
            <section className="aa-panel">
              <h2>Unable to check registration</h2>
              <p className="aa-panel__lead" role="alert">
                {error}
              </p>
              <Link className="aa-button" to="/admin/login">
                Return to admin sign in
                <ArrowRight size={18} />
              </Link>
            </section>
          </div>
        </section>
      </main>
    );
  }

  /* ---------- Loading ---------- */
  if (status === null) {
    return (
      <main className="aa-page">
        <AuthHeader status="Recruiter Workspace" />
        <div className="aa-state">Checking administrator registration…</div>
      </main>
    );
  }

  const requiresKey = Boolean(status.requires_key);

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
    if (requiresKey && !form.registration_key.trim()) {
      setError("Enter the admin registration key.");
      return;
    }

    setLoading(true);
    try {
      const payload = {
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        password: form.password,
      };
      if (requiresKey) {
        payload.registration_key = form.registration_key.trim();
      }

      const tokens = await adminSignup(payload);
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

  const strength = getStrength(form.password);

  return (
    <main className="aa-page">
      <AuthHeader
        status={requiresKey ? "Admin registration" : "Administrator setup"}
      />

      <section className="aa-shell">
        <div className="aa-card aa-card--signup">
          {/* LEFT: form */}
          <section className="aa-panel">
            <span className="aa-kicker">
              {requiresKey ? "ADMIN REGISTRATION" : "BOOTSTRAP SIGN UP"}
            </span>
            <h2>Create administrator account</h2>
            <p className="aa-panel__lead">
              {requiresKey
                ? "Use your work email, a strong password and the admin registration key."
                : "Use your work email and a strong password."}
            </p>

            {error && (
              <div className="aa-error" role="alert">
                {error}
              </div>
            )}

            <form className="aa-form" onSubmit={handleSubmit}>
              <div className="aa-field">
                <label htmlFor="admin-name">Full name</label>
                <div className="aa-input">
                  <UserRound size={18} />
                  <input
                    id="admin-name"
                    name="full_name"
                    placeholder="Your full name"
                    value={form.full_name}
                    onChange={handleChange}
                    autoComplete="name"
                    minLength={2}
                    maxLength={255}
                    required
                  />
                </div>
              </div>

              <div className="aa-field">
                <label htmlFor="admin-signup-email">Email address</label>
                <div className="aa-input">
                  <Mail size={18} />
                  <input
                    id="admin-signup-email"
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

              <div className="aa-row">
                <PasswordField
                  id="admin-signup-password"
                  name="password"
                  label="Password"
                  placeholder="12+ characters"
                  value={form.password}
                  onChange={handleChange}
                  autoComplete="new-password"
                  minLength={12}
                  maxLength={128}
                />

                <PasswordField
                  id="admin-confirm-password"
                  name="confirm_password"
                  label="Confirm password"
                  placeholder="Repeat password"
                  value={form.confirm_password}
                  onChange={handleChange}
                  autoComplete="new-password"
                  minLength={12}
                  maxLength={128}
                />
              </div>

              {strength > 0 && (
                <div className={`aa-meter aa-meter--${strength}`}>
                  <div className="aa-meter__bars" aria-hidden="true">
                    <i />
                    <i />
                    <i />
                    <i />
                  </div>
                  <span>{STRENGTH_LABELS[strength]}</span>
                </div>
              )}

              {requiresKey && (
                <PasswordField
                  id="admin-registration-key"
                  name="registration_key"
                  label="Admin registration key"
                  placeholder="Provided by your administrator"
                  value={form.registration_key}
                  onChange={handleChange}
                  autoComplete="off"
                  maxLength={256}
                />
              )}

              <button type="submit" className="aa-button" disabled={loading}>
                {loading ? "Creating account…" : "Create admin account"}
                {!loading && <ArrowRight size={18} />}
              </button>
            </form>

            <div className="aa-secure">
              <ShieldCheck size={14} />
              {requiresKey
                ? "Protected by an admin registration key"
                : "One-time setup · registration locks afterwards"}
            </div>

            <p className="aa-footer-link">
              Already have an account? <Link to="/admin/login">Sign in</Link>
            </p>
          </section>

          {/* RIGHT: icons + illustration */}
          <SignupVisual />
        </div>
      </section>
    </main>
  );
};

export default AdminSignup;