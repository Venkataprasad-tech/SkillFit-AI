import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  BadgeCheck,
  BarChart3,
  FileText,
  History,
  Mail,
  Sparkles,
  UserRound,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import UserMenu from "../components/common/UserMenu";
import ProfileEditor from "../components/candidate/ProfileEditor";
import ResumeLibrary from "../components/candidate/ResumeLibrary";
import ResumeUpload from "../components/candidate/ResumeUpload";
import InterviewHistory from "../components/candidate/InterviewHistory";
import StartInterviewAction from "../components/candidate/StartInterviewAction";

// Kept so the shared interview dialog styles keep working.
import "../styles/candidate-profile.css";
import "../styles/global.css";
import "../styles/CandidateWorkspace.css";

const TABS = [
  { id: "profile", label: "Profile", icon: UserRound },
  { id: "resumes", label: "Resumes", icon: FileText },
  { id: "interviews", label: "Interviews", icon: History },
];

const CandidateProfile = () => {
  const navigate = useNavigate();
  const { user, loadUserProfile } = useAuth();
  const [activeTab, setActiveTab] = useState("profile");
  const [resumeRefreshKey, setResumeRefreshKey] = useState(0);

  const fullName =
    user?.full_name ||
    localStorage.getItem("full_name") ||
    "Candidate";

  const email =
    user?.email ||
    localStorage.getItem("email") ||
    "Email unavailable";

  const initial = fullName.trim().charAt(0).toUpperCase() || "C";
  const firstName = fullName.trim().split(/\s+/)[0] || "Candidate";
  const activeIndex = Math.max(
    0,
    TABS.findIndex((tab) => tab.id === activeTab)
  );

  const handleProfileSaved = async () => {
    if (typeof loadUserProfile === "function") {
      await loadUserProfile();
    }
  };

  const handleOpenInterview = (interview) => {
    if (!interview?.id) return;

    sessionStorage.setItem("current_interview_id", interview.id);

    navigate("/interview/room", {
      state: {
        interviewId: interview.id,
      },
    });
  };

  return (
    <main className="cw-page">
      {/* rising horizon arc behind the page (decorative) */}
      <span className="cw-horizon" aria-hidden="true">
        <span className="cw-horizon__ring" />
      </span>

      {/* ---------- Floating header (same pill as the interview pages) ---------- */}
      <header className="cw-nav">
        <span className="cw-brand">
          <span className="cw-brand__mark">
            <Sparkles size={20} />
          </span>
          <span className="cw-brand__text">
            <span className="cw-brand__name">
              Skill<b>Fit</b> AI
            </span>
            <small>AI-Powered Workforce Assessment</small>
          </span>
        </span>

        <nav className="cw-nav__links" aria-label="Candidate navigation">
          <button
            type="button"
            className="cw-nav__link"
            onClick={() => navigate("/interview")}
          >
            <ArrowLeft size={16} />
            Back to Interview
          </button>
        </nav>

        <div className="cw-nav__right">
          <UserMenu />
        </div>
      </header>

      <div className="cw-container">
        {/* ---------- Hero: identity + primary action ---------- */}
        <section className="cw-hero">
          <span className="cw-hero__arc" aria-hidden="true" />

          <div className="cw-hero__avatar" aria-hidden="true">
            <span>{initial}</span>
          </div>

          <div className="cw-hero__text">
            <span className="cw-pill">
              <b>Candidate portal</b>
              <i>
                <Sparkles size={12} />
                Your workspace
              </i>
            </span>

            <h1>
              Welcome back, <span>{firstName}</span>
            </h1>

            <p>
              Manage your account, resumes, and interview journey from one
              place.
            </p>

            <div className="cw-hero__chips">
              <span className="cw-chip">
                <UserRound size={13} />
                {fullName}
              </span>
              <span className="cw-chip">
                <Mail size={13} />
                {email}
              </span>
              <span className="cw-chip cw-chip--accent">
                <BadgeCheck size={13} />
                Candidate
              </span>
            </div>
          </div>

          <div className="cw-hero__action">
            <StartInterviewAction />
            <p className="cw-hero__note">
              Choose a resume and begin your AI interview.
            </p>
          </div>
        </section>

        {/* ---------- Workspace ---------- */}
        <section className="cw-main">
          <div
            className="cw-tabs"
            role="tablist"
            aria-label="Candidate workspace"
            data-active={activeIndex}
          >
            <span className="cw-tabs__thumb" aria-hidden="true" />
            {TABS.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                role="tab"
                id={`cw-tab-${id}`}
                aria-selected={activeTab === id}
                aria-controls={`cw-panel-${id}`}
                className={`cw-tab ${activeTab === id ? "cw-tab--active" : ""}`}
                onClick={() => setActiveTab(id)}
              >
                <Icon size={16} />
                {label}
              </button>
            ))}
          </div>

          <div
            className="cw-panel"
            role="tabpanel"
            id="cw-panel-profile"
            aria-labelledby="cw-tab-profile"
            hidden={activeTab !== "profile"}
          >
            <section className="cw-card">
              <ProfileEditor onSaved={handleProfileSaved} />
            </section>
          </div>

          <div
            className="cw-panel"
            role="tabpanel"
            id="cw-panel-resumes"
            aria-labelledby="cw-tab-resumes"
            hidden={activeTab !== "resumes"}
          >
            <section className="cw-card">
              <ResumeLibrary refreshKey={resumeRefreshKey} />
            </section>
            <section className="cw-card">
              <ResumeUpload
                onUploaded={() => setResumeRefreshKey((key) => key + 1)}
              />
            </section>
          </div>

          <div
            className="cw-panel"
            role="tabpanel"
            id="cw-panel-interviews"
            aria-labelledby="cw-tab-interviews"
            hidden={activeTab !== "interviews"}
          >
            <section className="cw-card">
              <InterviewHistory onOpenInterview={handleOpenInterview} />
            </section>
          </div>
        </section>
      </div>
    </main>
  );
};

export default CandidateProfile;