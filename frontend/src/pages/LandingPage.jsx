import {
  ArrowRight,
  BriefcaseBusiness,
  CheckCircle2,
  Fingerprint,
  ShieldCheck,
  Sparkles,
  UserRound,
  Zap,
} from "lucide-react";

import "../styles/global.css";
import "../styles/LandingPage.css";


const roles = [
  {
    type: "candidate",
    eyebrow: "CANDIDATE PORTAL",
    title: "Candidate",
    description:
      "Build your skill profile, validate your experience and complete an AI-powered adaptive interview designed around your role.",
    features: [
      "Upload resume & career artifacts",
      "AI-powered skill & role understanding",
      "Adaptive voice interview & assessment",
    ],
    action: "Continue as Candidate",
    icon: UserRound,
  },
  {
    type: "admin",
    eyebrow: "RECRUITER WORKSPACE",
    title: "Admin / Recruiter",
    description:
      "Review candidate intelligence, interview evidence, evaluations and role alignment from one evidence-driven recruitment workspace.",
    features: [
      "Candidate profile & skill matrix",
      "Transcript, evidence & evaluations",
      "Assessment, benchmark & final decision",
    ],
    action: "Enter Recruiter Workspace",
    icon: BriefcaseBusiness,
  },
];


const RoleCard = ({ role, onSelect }) => {
  const Icon = role.icon;

  return (
    <button
      type="button"
      className={`landing-role-card landing-role-card--${role.type}`}
      onClick={() => onSelect(role.type)}
    >
      <div className="landing-role-card__light" />

      <div className="landing-role-card__scan" />

      <div className="landing-role-card__header">
        <div className="landing-role-card__icon">
          <Icon size={26} strokeWidth={1.8} />
        </div>

        <span className="landing-role-card__eyebrow">
          {role.eyebrow}
        </span>
      </div>

      <div className="landing-role-card__body">
        <h2>{role.title}</h2>

        <p className="landing-role-card__description">
          {role.description}
        </p>

        <div className="landing-role-card__features">
          {role.features.map((feature) => (
            <div
              key={feature}
              className="landing-role-card__feature"
            >
              <CheckCircle2
                size={16}
                strokeWidth={1.8}
              />

              <span>{feature}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="landing-role-card__footer">
        <span>{role.action}</span>

        <span className="landing-role-card__arrow">
          <ArrowRight size={18} />
        </span>
      </div>
    </button>
  );
};


const LandingPage = () => {
  const handleRoleSelect = (role) => {
    if (role === "candidate") {
      window.location.href = "/login";
      return;
    }

    window.location.href = "/admin/login";
  };

  return (
    <main className="landing-page">

      {/* Background */}
      <div className="landing-bg landing-bg--blue" />
      <div className="landing-bg landing-bg--violet" />
      <div className="landing-bg landing-bg--cyan" />

      <div className="landing-grid" />
      <div className="landing-noise" />

      <div className="landing-particles">
        <span />
        <span />
        <span />
        <span />
        <span />
        <span />
        <span />
        <span />
      </div>


      {/* Header */}
      <header className="landing-header">

        <div className="landing-brand">

          <div className="landing-brand__mark">
            <div className="landing-brand__mark-inner">
              <Fingerprint size={21} />
            </div>
          </div>

          <div className="landing-brand__text">
            <div className="landing-brand__name">
              Skill<span>Fit</span> AI
            </div>

            <div className="landing-brand__tagline">
              Smart Workforce Assessment
            </div>
          </div>

        </div>


        <nav className="landing-nav" aria-label="Page sections">
          <a href="#workspace">Workspaces</a>
          <a href="#process">How it works</a>
        </nav>


        <div className="landing-system-status">
          <span className="landing-system-status__dot" />
          AI Assessment Engine Online
        </div>

      </header>


      {/* Hero */}
      <section className="landing-hero">

        <div className="landing-hero__badge">
          <Sparkles size={14} />

          <span>
            INTELLIGENT WORKFORCE ASSESSMENT
          </span>
        </div>


        <h1 className="landing-hero__title">
          Where skills meet
          <span> intelligent assessment.</span>
        </h1>


        <p className="landing-hero__description">
          A unified platform for candidate understanding,
          adaptive AI interviews and evidence-driven
          workforce assessment.
        </p>


        <div className="landing-hero__cta">
          <a href="#workspace" className="landing-btn landing-btn--primary">
            Choose your workspace
            <ArrowRight size={16} />
          </a>

          <a href="#process" className="landing-btn landing-btn--ghost">
            How it works
          </a>
        </div>


        <div className="landing-hero__meta">

          <span>
            <Zap size={14} />
            AI Powered
          </span>

          <span>
            <ShieldCheck size={14} />
            Evidence Based
          </span>

          <span>
            <CheckCircle2 size={14} />
            Human Reviewed
          </span>

        </div>

      </section>


      {/* Role selection */}
      <section className="landing-selection" id="workspace">

        <div className="landing-selection__heading">

          <div>
            <span className="landing-selection__eyebrow">
              SELECT YOUR EXPERIENCE
            </span>

            <h2>
              Choose your workspace
            </h2>
          </div>

          <p>
            Select a portal to continue
          </p>

        </div>


        <div className="landing-role-grid">

          {roles.map((role) => (
            <RoleCard
              key={role.type}
              role={role}
              onSelect={handleRoleSelect}
            />
          ))}

        </div>

      </section>


      {/* Process */}
      <section className="landing-process" id="process">

        <div className="landing-process__item">
          <span>01</span>
          Understand
        </div>

        <div className="landing-process__line" />

        <div className="landing-process__item">
          <span>02</span>
          Assess
        </div>

        <div className="landing-process__line" />

        <div className="landing-process__item">
          <span>03</span>
          Evaluate
        </div>

        <div className="landing-process__line" />

        <div className="landing-process__item">
          <span>04</span>
          Decide
        </div>

      </section>


      <footer className="landing-footer">

        <span>Government of Karnataka</span>
        <span>•</span>
        <span>Skill Development Initiative</span>
        <span>•</span>
        <span>2026</span>

      </footer>

    </main>
  );
};


export default LandingPage;