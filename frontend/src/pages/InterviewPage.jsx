import {
  LogOut,
  Mic,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import { useEffect } from "react";
import { toast } from "react-toastify";

import { useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";

import "../styles/InterviewPage.css";


const InterviewPage = () => {
  const navigate = useNavigate();

  const {
    userType,
    logout,
  } = useAuth();


  // ==================================================
  // LOGOUT
  // ==================================================

  const handleLogout = () => {
    logout();

    navigate(
      "/login",
      {
        replace: true,
      }
    );
  };



  useEffect(() => {
  const googleLoginSuccess =
    sessionStorage.getItem("google_login_success");

  if (googleLoginSuccess) {
    toast.success(googleLoginSuccess);
    sessionStorage.removeItem("google_login_success");
  }
}, []);


  // ==================================================
  // START INTERVIEW
  // ==================================================

  const handleStartInterview = () => {
    console.log(
      "Interview session will start here."
    );

    // This is the entry point for the
    // realtime AI interview flow that
    // we will connect next.
  };


  // ==================================================
  // RENDER
  // ==================================================

  return (
    <main className="interview-page">

      {/* ==============================================
          BACKGROUND
          ============================================== */}

      <div
        className="interview-bg interview-bg--blue"
        aria-hidden="true"
      />

      <div
        className="interview-bg interview-bg--purple"
        aria-hidden="true"
      />

      <div
        className="interview-grid"
        aria-hidden="true"
      />


      {/* ==============================================
          HEADER
          ============================================== */}

      <header className="interview-header">

        <div className="interview-brand">

          <div className="interview-brand__mark">
            <Sparkles size={20} />
          </div>


          <div>

            <div className="interview-brand__name">
              Skill<span>Fit</span> AI
            </div>

            <div className="interview-brand__tagline">
              AI-Powered Workforce Assessment
            </div>

          </div>

        </div>


        <div className="interview-header__right">

          <div className="interview-status">

            <span className="interview-status__dot" />

            Candidate

          </div>


          <button
            type="button"
            className="interview-logout"
            onClick={handleLogout}
          >

            <LogOut size={16} />

            Logout

          </button>

        </div>

      </header>


      {/* ==============================================
          MAIN CONTENT
          ============================================== */}

      <section className="interview-shell">

        <div className="interview-card">


          {/* ============================================
              TOP BADGE
              ============================================ */}

          <div className="interview-kicker">

            <ShieldCheck size={16} />

            SECURE AI INTERVIEW

          </div>


          {/* ============================================
              TITLE
              ============================================ */}

          <h1 className="interview-title">

            Your interview
            <span> starts here.</span>

          </h1>


          <p className="interview-description">

            SkillFit AI will conduct an adaptive,
            conversational interview based on your
            profile, skills and experience.

          </p>


          {/* ============================================
              INTERVIEW INFORMATION
              ============================================ */}

          <div className="interview-info-grid">

            <div className="interview-info-card">

              <div className="interview-info-card__icon">
                <Mic size={20} />
              </div>

              <div>

                <strong>
                  Voice Interview
                </strong>

                <p>
                  Answer questions naturally using
                  your microphone.
                </p>

              </div>

            </div>


            <div className="interview-info-card">

              <div className="interview-info-card__icon">
                <Sparkles size={20} />
              </div>

              <div>

                <strong>
                  Adaptive AI
                </strong>

                <p>
                  Questions adapt according to
                  your responses.
                </p>

              </div>

            </div>


            <div className="interview-info-card">

              <div className="interview-info-card__icon">
                <ShieldCheck size={20} />
              </div>

              <div>

                <strong>
                  Evidence Based
                </strong>

                <p>
                  Responses are evaluated against
                  relevant skills.
                </p>

              </div>

            </div>

          </div>


          {/* ============================================
              USER TYPE
              ============================================ */}

          {userType && (
            <div className="interview-user-type">
              Signed in as{" "}
              <strong>
                {userType}
              </strong>
            </div>
          )}


          {/* ============================================
              START BUTTON
              ============================================ */}

          <button
            type="button"
            className="interview-start-button"
            onClick={handleStartInterview}
          >

            <Mic size={19} />

            Start Interview

          </button>


          {/* ============================================
              NOTE
              ============================================ */}

          <p className="interview-note">

            Make sure your microphone is connected
            and you are in a quiet environment.

          </p>

        </div>

      </section>


      {/* ==============================================
          FOOTER
          ============================================== */}

      <footer className="interview-footer">

        SkillFit AI

        <span>•</span>

        AI-Powered Workforce Assessment

        <span>•</span>

        2026

      </footer>

    </main>
  );
};


export default InterviewPage;