
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

import ProfileEditor from "../components/candidate/ProfileEditor";
import InterviewHistory from "../components/candidate/InterviewHistory";

import "../styles/candidate-profile.css";
import "../styles/global.css";

const CandidateProfile = () => {
  const navigate = useNavigate();
  const { user, loadUserProfile } = useAuth();

  const fullName =
    user?.full_name ||
    localStorage.getItem("full_name") ||
    "Candidate";

  const email =
    user?.email ||
    localStorage.getItem("email") ||
    "Email unavailable";

  const initial = fullName.trim().charAt(0).toUpperCase() || "C";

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
    <main className="candidate-dashboard">
      <header className="candidate-dashboard__header">
        <button
          type="button"
          className="candidate-dashboard__back"
          onClick={() => navigate("/interview")}
        >
          <span aria-hidden="true">←</span>
          <span>Back to Interview</span>
        </button>

        <span className="candidate-dashboard__brand">
          <span className="candidate-dashboard__brand-mark">S</span>
          SkillFit AI
        </span>
        <button
          type="button"
          className="candidate-dashboard__back"
          onClick={() => navigate("/candidate/results")}
        >
          My results
        </button>
      </header>

      <div className="candidate-dashboard__content">
        <section className="candidate-dashboard__intro">
          <p className="candidate-dashboard__eyebrow">
            CANDIDATE PORTAL
          </p>

          <h1>My Profile</h1>

          <p>
            Manage your account, resumes, and interview journey
            from one place.
          </p>
        </section>

        <div className="candidate-dashboard__sections">
          {/* Account overview */}
          <section
            className="candidate-profile-card candidate-profile-card--overview"
            aria-labelledby="account-overview-title"
          >
            <div className="candidate-profile-card__top">
              <div
                className="candidate-profile-card__avatar"
                aria-hidden="true"
              >
                {initial}
              </div>

              <div className="candidate-profile-card__identity">
                <p className="candidate-profile-card__overline">
                  YOUR ACCOUNT
                </p>

                <h2>{fullName}</h2>
                <p className="candidate-profile-card__email">
                  {email}
                </p>

                <span className="candidate-profile-card__role">
                  Candidate
                </span>
              </div>
            </div>

            <div className="candidate-profile-card__divider" />

            <h3 id="account-overview-title">
              Account information
            </h3>

            <div className="candidate-profile-card__details">
              <div className="candidate-profile-card__detail">
                <span>Full name</span>
                <strong>{fullName}</strong>
              </div>

              <div className="candidate-profile-card__detail">
                <span>Email address</span>
                <strong className="candidate-profile-card__email">
                  {email}
                </strong>
              </div>

              <div className="candidate-profile-card__detail">
                <span>Account type</span>
                <strong>Candidate</strong>
              </div>
            </div>
          </section>

          {/* Editable profile */}
          <section
            className="candidate-profile-card"
            aria-labelledby="edit-profile-title"
          >
            <div className="candidate-section-heading">
              <div>
                <p className="candidate-section-heading__eyebrow">
                  PERSONAL DETAILS
                </p>

                <h2 id="edit-profile-title">
                  Edit your profile
                </h2>

                <p>
                  Update your personal details, preferred language,
                  location, and skill category.
                </p>
              </div>
            </div>

            <ProfileEditor onSaved={handleProfileSaved} />
          </section>

          {/* Interview history */}
          <InterviewHistory
            onOpenInterview={handleOpenInterview}
          />
        </div>
      </div>
    </main>
  );
};

export default CandidateProfile;
