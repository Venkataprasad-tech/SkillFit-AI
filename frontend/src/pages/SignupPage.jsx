import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { toast } from "react-toastify";

import {
  ArrowRight,
  ChevronDown,
  Eye,
  EyeOff,
  Fingerprint,
  Globe2,
  LockKeyhole,
  Mail,
  Phone,
  Sparkles,
  UserRound,
} from "lucide-react";

import { candidateSignup } from "../services/authService";
import { useAuth } from "../context/AuthContext";

import "../styles/auth.css";
import "../styles/global.css";


const INITIAL_FORM = {
  full_name: "",
  phone_number: "",
  email: "",
  district: "",
  preferred_language: "",
  skill_category: "",
  password: "",
  confirm_password: "",
};


const LANGUAGES = [
  "English",
  "Hindi",
  "Kannada",
];


const SKILL_CATEGORIES = [
  "Software Development",
  "Data & Analytics",
  "Artificial Intelligence",
  "Machine Learning",
  "Cloud & DevOps",
  "Cybersecurity",
  "UI / UX & Design",
  "Business & Management",
];


// ==================================================
// DECORATIVE ILLUSTRATION (pure SVG, no logic)
// Styled by the .ill-* classes in auth.css
// ==================================================

const SignupIllustration = () => (
  <svg
    className="auth-illustration auth-illustration--signup"
    viewBox="0 0 420 320"
    role="img"
    aria-label="A candidate profile being created"
  >
    <ellipse className="ill-floor-glow" cx="210" cy="292" rx="150" ry="12" />

    {/* Profile card */}
    <g className="ill-float">
      <rect className="ill-dark" x="120" y="52" width="180" height="196" rx="18" />
      <path
        className="ill-ember-fill"
        d="M120 70a18 18 0 0 1 18-18h144a18 18 0 0 1 18 18v16H120z"
      />
      <circle className="ill-dark" cx="210" cy="96" r="26" />
      <path className="ill-line ill-blink" d="M200 92q3-4 6 0M214 92q3-4 6 0" />
      <path className="ill-line" d="M203 103q7 6 14 0" />
      <circle className="ill-cheek" cx="196" cy="100" r="3" />
      <circle className="ill-cheek" cx="224" cy="100" r="3" />
      <path className="ill-line" d="M168 142h84M184 156h52" />

      {[
        [176, 78],
        [198, 60],
        [220, 70],
      ].map(([y, w]) => (
        <g key={y}>
          <rect className="ill-ember-fill" x="148" y={y} width="14" height="14" rx="4" />
          <path className="ill-line" d={`M151 ${y + 7}l3 3 6-6`} />
          <path className="ill-line" d={`M172 ${y + 7}h${w}`} />
        </g>
      ))}
    </g>

    {/* Floating ID badge + shield + sparkles */}
    <g className="ill-float ill-float--b">
      <g transform="rotate(10 346 131)">
        <rect className="ill-dark" x="318" y="96" width="56" height="70" rx="9" />
        <path
          className="ill-ember-fill"
          d="M318 105a9 9 0 0 1 9-9h38a9 9 0 0 1 9 9v7h-56z"
        />
        <circle className="ill-line" cx="346" cy="134" r="9" />
        <path className="ill-line" d="M330 154h32" />
      </g>

      <path
        className="ill-dark"
        d="M62 108l28 10v28q0 26-28 38-28-12-28-38v-28z"
      />
      <path className="ill-check" d="M49 144l9 9 15-17" />

      <path
        className="ill-ember-fill ill-twinkle"
        d="M92 56l3 7 7 3-7 3-3 7-3-7-7-3 7-3z"
      />
      <path className="ill-line ill-twinkle" d="M330 60l6 6M336 60l-6 6" />
      <circle className="ill-ember-fill" cx="104" cy="200" r="3.5" />
      <path className="ill-ember-fill" d="M318 214l7 0-3.5-7z" />
    </g>

    {/* Resume + pencil */}
    <g className="ill-float">
      <rect className="ill-dark" x="52" y="214" width="46" height="58" rx="6" />
      <path className="ill-ember-fill" d="M84 214h8a6 6 0 0 1 6 6v8z" />
      <path className="ill-line" d="M62 238h26M62 248h20M62 258h24" />

      <rect
        className="ill-ember-fill ill-line"
        x="318"
        y="224"
        width="9"
        height="40"
        rx="2"
        transform="rotate(32 322 244)"
      />
    </g>

    <path className="ill-line ill-ground" d="M40 288h130M186 288h194" />
  </svg>
);


const SignupPage = () => {
  const navigate = useNavigate();

  const { login } = useAuth();

  const [form, setForm] =
    useState(INITIAL_FORM);

  const [showPassword, setShowPassword] =
    useState(false);

  const [showConfirmPassword, setShowConfirmPassword] =
    useState(false);

  const [error, setError] =
    useState("");

  const [loading, setLoading] =
    useState(false);


  const handleChange = (event) => {
    const {
      name,
      value,
    } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));

    if (error) {
      setError("");
    }
  };


  const validate = () => {

    if (
      !form.full_name.trim() ||
      !form.phone_number.trim() ||
      !form.email.trim() ||
      !form.district.trim() ||
      !form.preferred_language ||
      !form.skill_category ||
      !form.password ||
      !form.confirm_password
    ) {
      return "Please complete all fields.";
    }


    if (
      !/^\S+@\S+\.\S+$/.test(
        form.email
      )
    ) {
      return "Enter a valid email address.";
    }


    if (
      !/^[0-9+\-\s()]{10,15}$/.test(
        form.phone_number
      )
    ) {
      return "Enter a valid phone number.";
    }


    if (
      form.password.length < 8
    ) {
      return "Password must be at least 8 characters.";
    }


    if (
      form.password !==
      form.confirm_password
    ) {
      return "Passwords do not match.";
    }


    return "";
  };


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
    // CREATE ACCOUNT
    // ==============================================

    const tokens =
      await candidateSignup({

        full_name:
          form.full_name.trim(),

        phone_number:
          form.phone_number.trim(),

        email:
          form.email.trim(),

        district:
          form.district.trim(),

        preferred_language:
          form.preferred_language,

        skill_category:
          form.skill_category,

        password:
          form.password,

      });


    // ==============================================
    // STORE JWT
    // ==============================================

    login(
      tokens,
      "candidate"
    );


    // ==============================================
    // SUCCESS TOAST
    // ==============================================

    toast.success(
      "Account created successfully!"
    );


    // ==============================================
    // REDIRECT
    // ==============================================

    navigate(
      "/interview",
      {
        replace: true,
      }
    );

  } catch (requestError) {

    console.error(
      "Candidate signup failed:",
      requestError
    );


    const message =
      requestError?.response?.data?.detail ||
      "Account creation failed. Please try again.";


    setError(message);

    toast.error(message);

  } finally {

    setLoading(false);

  }
};


  return (
    <main className="auth-page">

      {/* =====================================================
          BACKGROUND
          ===================================================== */}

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
      </div>


      {/* =====================================================
          HEADER
          ===================================================== */}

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
          Candidate Registration
        </div>

      </header>


      {/* =====================================================
          MAIN CARD
          ===================================================== */}

      <section className="auth-shell auth-shell--signup">

        <div className="auth-card auth-card--signup auth-card--flip">

          {/* Visual panel (shown on the right on desktop) */}

          <aside className="auth-card__visual">

            <div className="auth-card__visual-orb" />

            {/* Illustration */}

            <SignupIllustration />

            <div className="auth-card__eyebrow">
              <Sparkles size={14} />
              BUILD YOUR CANDIDATE PROFILE
            </div>

            <h1>
              Your journey
              <span> starts here.</span>
            </h1>

            <p>
              Tell us a little about yourself.
              SkillFit AI uses this information to
              create the foundation for your assessment.
            </p>


            <div className="auth-onboarding-map">

              <div className="auth-map-node">
                <span>01</span>
                Profile
              </div>

              <div className="auth-map-line" />

              <div className="auth-map-node">
                <span>02</span>
                Skills
              </div>

              <div className="auth-map-line" />

              <div className="auth-map-node">
                <span>03</span>
                Assessment
              </div>

            </div>


            <div className="auth-profile-note">

              <Fingerprint size={18} />

              <div>
                <strong>
                  One profile. Multiple insights.
                </strong>

                <small>
                  Your information will support
                  candidate understanding and
                  assessment workflows.
                </small>
              </div>

            </div>

          </aside>


          {/* Form */}

          <section className="auth-form-panel">

            <div className="auth-form-header">

              <span className="auth-form-kicker">
                CANDIDATE REGISTRATION
              </span>

              <h2>
                Create your account
              </h2>

              <p>
                Enter your details to begin with
                SkillFit AI.
              </p>

            </div>


            {error && (
              <div className="auth-error">
                {error}
              </div>
            )}


            <form
              className="auth-form auth-form--signup"
              onSubmit={handleSubmit}
            >

              {/* =================================================
                  FULL NAME
                  ================================================= */}

              <div className="auth-input-group">

                <label htmlFor="full_name">
                  Full name
                </label>

                <div className="auth-input">

                  <UserRound size={18} />

                  <input
                    id="full_name"
                    name="full_name"
                    type="text"
                    placeholder="Enter your full name"
                    value={form.full_name}
                    onChange={handleChange}
                    autoComplete="name"
                  />

                </div>

              </div>


              {/* =================================================
                  PHONE
                  ================================================= */}

              <div className="auth-input-group">

                <label htmlFor="phone_number">
                  Phone number
                </label>

                <div className="auth-input">

                  <Phone size={18} />

                  <input
                    id="phone_number"
                    name="phone_number"
                    type="tel"
                    placeholder="Enter your phone number"
                    value={form.phone_number}
                    onChange={handleChange}
                    autoComplete="tel"
                  />

                </div>

              </div>


              {/* =================================================
                  EMAIL
                  ================================================= */}

              <div className="auth-input-group">

                <label htmlFor="signup-email">
                  Email address
                </label>

                <div className="auth-input">

                  <Mail size={18} />

                  <input
                    id="signup-email"
                    name="email"
                    type="email"
                    placeholder="you@example.com"
                    value={form.email}
                    onChange={handleChange}
                    autoComplete="email"
                  />

                </div>

              </div>


              {/* =================================================
                  DISTRICT
                  ================================================= */}

              <div className="auth-input-group">

                <label htmlFor="district">
                  District
                </label>

                <div className="auth-input">

                  <Globe2 size={18} />

                  <input
                    id="district"
                    name="district"
                    type="text"
                    placeholder="Enter your district"
                    value={form.district}
                    onChange={handleChange}
                    autoComplete="address-level2"
                  />

                </div>

              </div>


              {/* =================================================
                  LANGUAGE
                  ================================================= */}

              <div className="auth-input-group">

                <label htmlFor="preferred_language">
                  Preferred language
                </label>

                <div className="auth-input auth-select">

                  <Globe2 size={18} />

                  <select
                    id="preferred_language"
                    name="preferred_language"
                    value={form.preferred_language}
                    onChange={handleChange}
                  >
                    <option value="">
                      Select preferred language
                    </option>

                    {LANGUAGES.map(
                      (language) => (
                        <option
                          value={language}
                          key={language}
                        >
                          {language}
                        </option>
                      )
                    )}
                  </select>

                  <ChevronDown
                    size={17}
                    className="auth-select-arrow"
                  />

                </div>

              </div>


              {/* =================================================
                  SKILL CATEGORY
                  ================================================= */}

              <div className="auth-input-group">

                <label htmlFor="skill_category">
                  Skill category
                </label>

                <div className="auth-input auth-select">

                  <Sparkles size={18} />

                  <select
                    id="skill_category"
                    name="skill_category"
                    value={form.skill_category}
                    onChange={handleChange}
                  >
                    <option value="">
                      Select skill category
                    </option>

                    {SKILL_CATEGORIES.map(
                      (category) => (
                        <option
                          value={category}
                          key={category}
                        >
                          {category}
                        </option>
                      )
                    )}
                  </select>

                  <ChevronDown
                    size={17}
                    className="auth-select-arrow"
                  />

                </div>

              </div>


              {/* =================================================
                  PASSWORD
                  ================================================= */}

              <div className="auth-input-group">

                <label htmlFor="signup-password">
                  Password
                </label>

                <div className="auth-input">

                  <LockKeyhole size={18} />

                  <input
                    id="signup-password"
                    name="password"
                    type={
                      showPassword
                        ? "text"
                        : "password"
                    }
                    placeholder="Create a secure password"
                    value={form.password}
                    onChange={handleChange}
                    autoComplete="new-password"
                  />

                  <button
                    type="button"
                    className="auth-password-toggle"
                    onClick={() =>
                      setShowPassword(
                        (previous) => !previous
                      )
                    }
                  >
                    {showPassword ? (
                      <EyeOff size={17} />
                    ) : (
                      <Eye size={17} />
                    )}
                  </button>

                </div>

              </div>


              {/* =================================================
                  CONFIRM PASSWORD
                  ================================================= */}

              <div className="auth-input-group">

                <label htmlFor="confirm_password">
                  Confirm password
                </label>

                <div className="auth-input">

                  <LockKeyhole size={18} />

                  <input
                    id="confirm_password"
                    name="confirm_password"
                    type={
                      showConfirmPassword
                        ? "text"
                        : "password"
                    }
                    placeholder="Re-enter your password"
                    value={
                      form.confirm_password
                    }
                    onChange={handleChange}
                    autoComplete="new-password"
                  />

                  <button
                    type="button"
                    className="auth-password-toggle"
                    onClick={() =>
                      setShowConfirmPassword(
                        (previous) => !previous
                      )
                    }
                  >
                    {showConfirmPassword ? (
                      <EyeOff size={17} />
                    ) : (
                      <Eye size={17} />
                    )}
                  </button>

                </div>

              </div>


              {/* Submit */}

              <button
                type="submit"
                className="auth-primary-button"
                disabled={loading}
              >

                {loading
                  ? "Creating account..."
                  : "Create account"}

                {!loading && (
                  <ArrowRight size={17} />
                )}

              </button>

            </form>


            <div className="auth-switch">

              <span>
                Already have an account?
              </span>

              <Link to="/login">
                Sign in
                <ArrowRight size={14} />
              </Link>

            </div>


            <div className="auth-security">

              <Fingerprint size={15} />

              Your profile data is securely
              handled by the SkillFit AI backend.

            </div>

          </section>

        </div>

      </section>


      <footer className="auth-footer">
        Government of Karnataka
        <span>•</span>
        Skill Development Initiative
        <span>•</span>
        2026
      </footer>

    </main>
  );
};


export default SignupPage;