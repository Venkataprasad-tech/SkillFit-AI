import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowLeft,
  BadgeCheck,
  BarChart3,
  Eye,
  EyeOff,
  FileText,
  KeyRound,
  LockKeyhole,
  Mic,
  ShieldCheck,
  Sparkles,
  UserCog,
  UserRoundCheck,
  Users,
} from "lucide-react";

/* ==========================================================================
   AuthHeader
   Same structure as the InterviewPage header: full-width flat bar,
   brand mark + name + tagline on the left, status on the right.
   ========================================================================== */
export const AuthHeader = ({ status = "Recruiter Workspace" }) => (
  <header className="aa-topbar">
    <Link to="/" className="aa-topbar__brand">
      <div className="aa-topbar__mark">
        <Sparkles size={20} />
      </div>
      <div>
        <div className="aa-topbar__name">
          Skill<span>Fit</span> AI
        </div>
        <div className="aa-topbar__tagline">
          AI-Powered Workforce Assessment
        </div>
      </div>
    </Link>

    <div className="aa-topbar__right">
      <Link to="/" className="aa-topbar__home">
        <ArrowLeft size={15} />
        Home
      </Link>
      <div className="aa-topbar__status">
        <span className="aa-topbar__dot" />
        {status}
      </div>
    </div>
  </header>
);

/* ==========================================================================
   PasswordField
   Label + lock icon + input + show/hide toggle.
   ========================================================================== */
export const PasswordField = ({
  id,
  name,
  label,
  placeholder,
  value,
  onChange,
  autoComplete,
  minLength,
  maxLength,
}) => {
  const [visible, setVisible] = useState(false);

  return (
    <div className="aa-field">
      <label htmlFor={id}>{label}</label>
      <div className="aa-input">
        <LockKeyhole size={18} />
        <input
          id={id}
          name={name}
          type={visible ? "text" : "password"}
          placeholder={placeholder}
          value={value}
          onChange={onChange}
          autoComplete={autoComplete}
          minLength={minLength}
          maxLength={maxLength}
          required
        />
        <button
          type="button"
          className="aa-input__toggle"
          onClick={() => setVisible((current) => !current)}
          aria-label={visible ? "Hide password" : "Show password"}
        >
          {visible ? <EyeOff size={18} /> : <Eye size={18} />}
        </button>
      </div>
    </div>
  );
};

/* ==========================================================================
   LoginVisual  (LEFT side of the admin login card)
   A mock "candidate evaluation" card with floating icon chips.
   ========================================================================== */
const LOGIN_POINTS = [
  "AI-scored interviews with evidence",
  "Resume claims validated by answers",
  "You make the final hiring decision",
];

const SKILL_BARS = [
  { label: "Technical depth", value: 88 },
  { label: "Problem solving", value: 79 },
  { label: "Communication", value: 84 },
];

export const LoginVisual = () => (
  <aside className="aa-visual aa-visual--login">
    <div className="aa-visual__top">
      <span className="aa-eyebrow">
        <ShieldCheck size={13} />
        RECRUITER WORKSPACE
      </span>
      <h1>
        Review every interview with <span>clarity.</span>
      </h1>
      <p>
        See AI evaluations, skill evidence and candidate reports in one
        place, then make the final call.
      </p>
    </div>

    <div className="aa-art" aria-hidden="true">
      <div className="aa-art__orbit aa-art__orbit--1" />
      <div className="aa-art__orbit aa-art__orbit--2" />

      <div className="aa-float aa-float--a">
        <span className="aa-float__icon">
          <Mic size={16} />
        </span>
        <div>
          <strong>Voice interview</strong>
          <span>Transcript captured</span>
        </div>
      </div>

      <div className="aa-float aa-float--b">
        <span className="aa-float__icon aa-float__icon--light">
          <FileText size={16} />
        </span>
        <div>
          <strong>Resume parsed</strong>
          <span>Skills extracted</span>
        </div>
      </div>

      <div className="aa-card-main">
        <div className="aa-card-main__head">
          <div className="aa-avatar">AK</div>
          <div>
            <strong>Candidate evaluation</strong>
            <span>Backend Engineer</span>
          </div>
          <span className="aa-tag">AI scored</span>
        </div>

        <div className="aa-card-main__body">
          <div className="aa-gauge">
            <svg viewBox="0 0 100 100">
              <circle className="aa-gauge__track" cx="50" cy="50" r="40" />
              <circle
                className="aa-gauge__value"
                cx="50"
                cy="50"
                r="40"
                strokeDasharray="251.3"
                strokeDashoffset="45.2"
              />
            </svg>
            <div>
              <b>82</b>
              <span>ROLE FIT</span>
            </div>
          </div>

          <div className="aa-bars">
            {SKILL_BARS.map(({ label, value }) => (
              <div className="aa-bars__row" key={label}>
                <span>{label}</span>
                <i>
                  <b style={{ width: `${value}%` }} />
                </i>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="aa-float aa-float--c">
        <span className="aa-float__icon">
          <BadgeCheck size={16} />
        </span>
        <div>
          <strong>Admin decision</strong>
          <span>Human in the loop</span>
        </div>
      </div>
    </div>

    <ul className="aa-points">
      {LOGIN_POINTS.map((point) => (
        <li key={point}>
          <BarChart3 size={15} />
          {point}
        </li>
      ))}
    </ul>
  </aside>
);

/* ==========================================================================
   SignupVisual  (RIGHT side of the admin signup card)
   Glow-arc vault, orbit icon nodes and the three setup steps.
   Text can be overridden (used by the "registration closed" state).
   ========================================================================== */
const SETUP_STEPS = [
  {
    icon: UserCog,
    title: "Create the administrator",
    text: "Use your work email and full name.",
  },
  {
    icon: KeyRound,
    title: "Set a strong password",
    text: "At least 12 characters, mixed case, a number and a symbol.",
  },
  {
    icon: UserRoundCheck,
    title: "Sign in and review candidates",
    text: "Registration locks once the account exists.",
  },
];

export const SignupVisual = ({
  eyebrow = "ADMINISTRATOR ACCESS",
  title = "Set up your",
  highlight = " control room.",
  text = "Create the first administrator to review AI interview evaluations and make the final hiring decisions.",
}) => (
  <aside className="aa-visual aa-visual--signup">
    <div className="aa-visual__top">
      <span className="aa-eyebrow">
        <ShieldCheck size={13} />
        {eyebrow}
      </span>
      <h1>
        {title}
        <span>{highlight}</span>
      </h1>
      <p>{text}</p>
    </div>

    <div className="aa-vault" aria-hidden="true">
      <div className="aa-vault__arc" />
      <div className="aa-vault__ring aa-vault__ring--1" />
      <div className="aa-vault__ring aa-vault__ring--2" />
      <div className="aa-vault__ring aa-vault__ring--3" />

      <div className="aa-vault__core">
        <ShieldCheck size={40} />
      </div>

      <span className="aa-vault__node aa-vault__node--1">
        <UserCog size={18} />
      </span>
      <span className="aa-vault__node aa-vault__node--2">
        <KeyRound size={18} />
      </span>
      <span className="aa-vault__node aa-vault__node--3">
        <LockKeyhole size={18} />
      </span>
      <span className="aa-vault__node aa-vault__node--4">
        <Users size={18} />
      </span>
    </div>

    <ol className="aa-steps">
      {SETUP_STEPS.map(({ icon: Icon, title: stepTitle, text: stepText }, index) => (
        <li key={stepTitle}>
          <span className="aa-steps__num">0{index + 1}</span>
          <span className="aa-steps__icon">
            <Icon size={17} />
          </span>
          <div>
            <strong>{stepTitle}</strong>
            <span>{stepText}</span>
          </div>
        </li>
      ))}
    </ol>
  </aside>
);