import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import {
  ArrowRight,
  Eye,
  EyeOff,
  Fingerprint,
  LockKeyhole,
  Mail,
  Sparkles,
} from "lucide-react";

import { FcGoogle } from "react-icons/fc";

import { toast } from "react-toastify";

import { candidateLogin } from "../services/authService";
import { useAuth } from "../context/AuthContext";

import "../styles/auth.css";
import "../styles/global.css";


// ==================================================
// DECORATIVE ILLUSTRATION (pure SVG, no logic)
// Styled by the .ill-* classes in auth.css
// ==================================================

const LoginIllustration = () => (
  <svg
    className="auth-illustration"
    viewBox="0 0 420 320"
    role="img"
    aria-label="A calm candidate preparing at a desk"
  >
    <ellipse className="ill-floor-glow" cx="210" cy="286" rx="160" ry="12" />

    {/* Floating document character */}
    <g className="ill-float">
      <rect className="ill-dark" x="170" y="30" width="64" height="76" rx="9" />
      <path className="ill-ember-fill" d="M214 30h11a9 9 0 0 1 9 9v11z" />
      <path className="ill-line ill-blink" d="M188 66q4-6 8 0M208 66q4-6 8 0" />
      <path className="ill-line" d="M193 80q9 8 18 0" />
      <circle className="ill-cheek" cx="184" cy="78" r="4" />
      <circle className="ill-cheek" cx="220" cy="78" r="4" />
      <path className="ill-line" d="M170 92q-18 6-14 22M234 92q18 6 14 22" />
      <path className="ill-line" d="M176 116q26 14 52 0" />
      <path className="ill-line ill-twinkle" d="M252 34l6-5M256 46h9M250 24l2-7" />
    </g>

    {/* Floating tools */}
    <g className="ill-float ill-float--b">
      <rect className="ill-ember-fill ill-line" x="96" y="146" width="9" height="36" rx="2" transform="rotate(28 100 164)" />
      <rect className="ill-dark ill-line" x="300" y="150" width="14" height="46" rx="2" transform="rotate(38 307 173)" />
      <path className="ill-line" d="M304 160l5 4M300 168l5 4M296 176l5 4" transform="rotate(0)" />
      <path className="ill-line" d="M132 150l30 12" />
      <circle className="ill-ember-fill" cx="138" cy="112" r="3.5" />
      <path className="ill-ember-fill" d="M120 128l7 0-3.5-7z" />
      <path className="ill-line" d="M262 138h18M266 146h10" />
      <path className="ill-line" d="M268 112l5 5M273 112l-5 5" />
    </g>

    {/* Chair (behind desk) */}
    <rect className="ill-soft ill-line" x="126" y="170" width="36" height="34" rx="6" />
    <rect className="ill-soft ill-line" x="122" y="232" width="44" height="9" rx="3" />
    <path className="ill-line" d="M144 241v26M124 270h40" />
    <circle className="ill-dark ill-line" cx="126" cy="274" r="3" />
    <circle className="ill-dark ill-line" cx="162" cy="274" r="3" />

    {/* Desk */}
    <rect className="ill-ember-fill ill-line" x="70" y="214" width="280" height="11" rx="3" />
    <rect className="ill-ember-fill ill-line" x="92" y="225" width="9" height="53" rx="2" />
    <rect className="ill-ember-fill ill-line" x="318" y="225" width="9" height="53" rx="2" />
    <rect className="ill-dark ill-line" x="101" y="225" width="26" height="20" rx="2" />

    {/* Laptop */}
    <rect className="ill-dark ill-line" x="192" y="160" width="76" height="46" rx="5" />
    <circle className="ill-line ill-pulse" cx="230" cy="183" r="8" />
    <rect className="ill-soft ill-line" x="184" y="205" width="92" height="9" rx="3" />

    {/* Mug, briefcase, bulb */}
    <rect className="ill-ember-fill ill-line" x="86" y="198" width="14" height="16" rx="2" />
    <path className="ill-line" d="M100 202q7 0 7 6t-7 5" />
    <rect className="ill-ember-fill ill-line" x="334" y="250" width="30" height="28" rx="4" />
    <path className="ill-line" d="M342 250v-5h14v5" />
    <g className="ill-bulb">
      <circle className="ill-bulb-glass ill-line" cx="302" cy="192" r="9" />
      <rect className="ill-dark ill-line" x="298" y="201" width="8" height="6" rx="1.5" />
      <path className="ill-line ill-twinkle" d="M302 174v-5M290 178l-4-3M314 178l4-3" />
    </g>

    {/* Ground */}
    <path className="ill-line ill-ground" d="M50 282h92M158 282h212" />
  </svg>
);


const LoginPage = () => {
  const navigate = useNavigate();

  const { login } = useAuth();


  // ==================================================
  // FORM STATE
  // ==================================================

  const [form, setForm] = useState({
    email: "",
    password: "",
  });


  const [showPassword, setShowPassword] =
    useState(false);

  const [error, setError] =
    useState("");

  const [loading, setLoading] =
    useState(false);


  // ==================================================
  // HANDLE INPUT CHANGES
  // ==================================================

  const handleChange = (event) => {
    const {
      name,
      value,
    } = event.target;


    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));


    // Clear previous error while typing
    if (error) {
      setError("");
    }
  };


  // ==================================================
  // VALIDATE FORM
  // ==================================================

  const validate = () => {

    // Empty fields
    if (
      !form.email.trim() ||
      !form.password.trim()
    ) {
      return (
        "Email and password are required."
      );
    }


    // Email format
    if (
      !/^\S+@\S+\.\S+$/.test(
        form.email.trim()
      )
    ) {
      return (
        "Enter a valid email address."
      );
    }


    // Password length
    if (
      form.password.length < 8
    ) {
      return (
        "Password must be at least 8 characters."
      );
    }


    return "";
  };


  // ==================================================
  // EMAIL / PASSWORD LOGIN
  // ==================================================

  const handleSubmit = async (event) => {

    event.preventDefault();


    const validationError =
      validate();


    if (validationError) {

      setError(
        validationError
      );

      toast.error(
        validationError
      );

      return;
    }


    setLoading(true);
    setError("");


    try {

      // ==============================================
      // LOGIN
      // ==============================================

      const tokens =
        await candidateLogin({
          email:
            form.email.trim(),
          password:
            form.password,
        });


      // ==============================================
      // SAVE JWT
      // ==============================================

      login(
        tokens,
        "candidate"
      );


      // ==============================================
      // TOAST
      // ==============================================

      toast.success(
        "Sign-in successful!"
      );


      // ==============================================
      // INTERVIEW
      // ==============================================

      navigate(
        "/interview",
        {
          replace: true,
        }
      );

    } catch (requestError) {

      console.error(
        "Candidate login failed:",
        requestError
      );


      const message =
        requestError?.response?.data?.detail ||
        "Login failed. Please check your credentials.";


      setError(message);

      toast.error(message);

    } finally {

      setLoading(false);

    }
  };


  // ==================================================
  // GOOGLE LOGIN
  // ==================================================

  const handleGoogle = () => {

    const apiBaseUrl =
      import.meta.env.VITE_API_URL ||
      "http://127.0.0.1:8001/api/v1";


    const normalizedApiBaseUrl =
      apiBaseUrl.replace(
        /\/$/,
        ""
      );


    const googleLoginUrl =
      `${normalizedApiBaseUrl}/auth/candidate/google`;


    console.log(
      "Starting Google OAuth:",
      googleLoginUrl
    );


    window.location.assign(
      googleLoginUrl
    );
  };


  // ==================================================
  // RENDER
  // ==================================================

  return (
    <main className="auth-page">

      {/* BACKGROUND */}

      <div className="auth-bg auth-bg--blue" />
      <div className="auth-bg auth-bg--purple" />
      <div className="auth-bg auth-bg--cyan" />

      <div className="auth-grid" />
      <div className="auth-noise" />

      <div className="auth-particles">
        <span />
        <span />
        <span />
        <span />
        <span />
        <span />
        <span />
      </div>


      {/* HEADER */}

      <header className="auth-header">

        <Link
          to="/"
          className="auth-brand"
        >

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

          Candidate Portal

        </div>

      </header>


      {/* MAIN AUTH CARD */}

      <section className="auth-shell">

        <div className="auth-card">


          {/* LEFT INFORMATION PANEL */}

          <aside className="auth-card__visual">

            <div className="auth-card__visual-orb" />


            {/* Illustration */}

            <LoginIllustration />


            <div className="auth-card__eyebrow">

              <Sparkles size={14} />

              SMART WORKFORCE ASSESSMENT

            </div>


            <h1>

              Turn your

              <span>
                {" "}
                skills{" "}
              </span>

              into evidence.

            </h1>


            <p>
              Build your candidate profile, validate your
              capabilities and experience an adaptive
              AI-powered assessment.
            </p>


            <div className="auth-feature-stack">


              {/* Feature 01 */}

              <div className="auth-feature">

                <span>
                  01
                </span>


                <div>

                  <strong>
                    Candidate Intelligence
                  </strong>

                  <small>
                    Structured profile from your experience
                  </small>

                </div>

              </div>


              {/* Feature 02 */}

              <div className="auth-feature">

                <span>
                  02
                </span>


                <div>

                  <strong>
                    Adaptive Assessment
                  </strong>

                  <small>
                    Interview experiences aligned to your role
                  </small>

                </div>

              </div>


              {/* Feature 03 */}

              <div className="auth-feature">

                <span>
                  03
                </span>


                <div>

                  <strong>
                    Evidence-Based Results
                  </strong>

                  <small>
                    Skills validated through interview evidence
                  </small>

                </div>

              </div>

            </div>

          </aside>


          {/* RIGHT FORM PANEL */}

          <section className="auth-form-panel">


            {/* Form heading */}

            <div className="auth-form-header">

              <span className="auth-form-kicker">
                CANDIDATE ACCESS
              </span>


              <h2>
                Welcome back
              </h2>


              <p>
                Sign in to continue your SkillFit AI journey.
              </p>

            </div>


            {/* ERROR MESSAGE */}

            {error && (
              <div
                className="auth-error"
                role="alert"
                aria-live="polite"
              >
                {error}
              </div>
            )}


            {/* LOGIN FORM */}

            <form
              className="auth-form"
              onSubmit={handleSubmit}
            >


              {/* EMAIL */}

              <div className="auth-input-group">

                <label htmlFor="login-email">
                  Email address
                </label>


                <div className="auth-input">

                  <Mail size={18} />


                  <input
                    id="login-email"
                    name="email"
                    type="email"
                    value={form.email}
                    onChange={handleChange}
                    placeholder="you@example.com"
                    autoComplete="email"
                    required
                    disabled={loading}
                  />

                </div>

              </div>


              {/* PASSWORD */}

              <div className="auth-input-group">


                <div className="auth-label-row">

                  <label htmlFor="login-password">
                    Password
                  </label>


                  <button
                    type="button"
                    className="auth-forgot"
                    onClick={() =>
                      setError(
                        "Password recovery will be connected next."
                      )
                    }
                    disabled={loading}
                  >
                    Forgot password?
                  </button>

                </div>


                <div className="auth-input">

                  <LockKeyhole size={18} />


                  <input
                    id="login-password"
                    name="password"
                    type={
                      showPassword
                        ? "text"
                        : "password"
                    }
                    value={form.password}
                    onChange={handleChange}
                    placeholder="Enter your password"
                    autoComplete="current-password"
                    required
                    disabled={loading}
                  />


                  <button
                    type="button"
                    className="auth-password-toggle"
                    onClick={() =>
                      setShowPassword(
                        (previous) =>
                          !previous
                      )
                    }
                    aria-label={
                      showPassword
                        ? "Hide password"
                        : "Show password"
                    }
                    disabled={loading}
                  >

                    {showPassword ? (
                      <EyeOff size={17} />
                    ) : (
                      <Eye size={17} />
                    )}

                  </button>

                </div>

              </div>


              {/* SUBMIT BUTTON */}

              <button
                type="submit"
                className="auth-primary-button"
                disabled={loading}
              >

                {loading
                  ? "Signing in..."
                  : "Sign in"}


                {!loading && (
                  <ArrowRight size={17} />
                )}

              </button>


              {/* DIVIDER */}

              <div className="auth-divider">

                <span />

                <p>
                  OR
                </p>

                <span />

              </div>


              {/* GOOGLE LOGIN */}

              <button
                type="button"
                className="auth-google-button"
                onClick={handleGoogle}
                disabled={loading}
              >

                <FcGoogle
                  className="auth-google-icon"
                />


                Continue with Google

              </button>

            </form>


            {/* SIGNUP LINK */}

            <div className="auth-switch">

              <span>
                Don't have a SkillFit account?
              </span>


              <Link to="/signup">

                Create account

                <ArrowRight size={14} />

              </Link>

            </div>


            {/* SECURITY MESSAGE */}

            <div className="auth-security">

              <Fingerprint size={15} />

              Your account is protected by
              secure authentication.

            </div>

          </section>

        </div>

      </section>


      {/* FOOTER */}

      <footer className="auth-footer">

        Government of Karnataka

        <span>
          •
        </span>

        Skill Development Initiative

        <span>
          •
        </span>

        2026

      </footer>

    </main>
  );
};


export default LoginPage;