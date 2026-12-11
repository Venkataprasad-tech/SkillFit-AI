import { useLocation, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from "lucide-react";

import "../styles/global.css";
import "../styles/InterviewFinishPage.css";

const NEXT_STEPS = [
  {
    icon: LockKeyhole,
    title: "Answers secured",
    text: "Your responses and transcript were saved securely.",
  },
  {
    icon: ClipboardCheck,
    title: "Team review",
    text: "The recruiting team reviews your interview.",
  },
  {
    icon: UserCheck,
    title: "Decision & update",
    text: "You will be contacted about the outcome.",
  },
];

const InterviewFinishPage = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const interviewId = location.state?.interviewId;
  const reference = interviewId
    ? String(interviewId).slice(0, 8).toUpperCase()
    : null;

  return (
    <main className="fi-page">
      <div className="fi-glow fi-glow--top" aria-hidden="true" />
      <div className="fi-glow fi-glow--bottom" aria-hidden="true" />

      <header className="fi-brand">
        <div className="fi-brand__mark">
          <Sparkles size={20} />
        </div>
        <div>
          <div className="fi-brand__name">
            Skill<span>Fit</span> AI
          </div>
          <div className="fi-brand__tagline">Smart Workforce Assessment</div>
        </div>
      </header>

      <section className="fi-card" role="status">
        <div className="fi-badge" aria-hidden="true">
          <span className="fi-badge__ring fi-badge__ring--1" />
          <span className="fi-badge__ring fi-badge__ring--2" />
          <span className="fi-badge__core">
            <CheckCircle2 size={38} strokeWidth={2} />
          </span>
        </div>

        <p className="fi-eyebrow">INTERVIEW SUBMITTED</p>
        <h1>Thank you for completing the interview.</h1>
        <p className="fi-lead">
          Your answers have been securely saved, You will receive your results as a PDF via email!
        </p>

        {reference && (
          <div className="fi-reference">
            <span>REFERENCE</span>
            <strong>{reference}</strong>
          </div>
        )}

        <ol className="fi-steps">
          {NEXT_STEPS.map(({ icon: Icon, title, text }, index) => (
            <li key={title} className="fi-step">
              <span className="fi-step__icon">
                <Icon size={18} />
              </span>
              <span className="fi-step__index">0{index + 1}</span>
              <strong>{title}</strong>
              <p>{text}</p>
            </li>
          ))}
        </ol>

        <button
          type="button"
          className="fi-button"
          onClick={() => navigate("/candidate/profile", { replace: true })}
        >
          Return to candidate profile
          <ArrowRight size={18} />
        </button>

        <div className="fi-security">
          <ShieldCheck size={15} />
          Transcript and interview data are available to authorized admins.
        </div>
      </section>
    </main>
  );
};

export default InterviewFinishPage;