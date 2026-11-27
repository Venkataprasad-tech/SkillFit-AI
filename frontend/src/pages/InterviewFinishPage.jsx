import { CheckCircle2, ShieldCheck } from "lucide-react";
import { useNavigate } from "react-router-dom";
import "../styles/InterviewPage.css";
import "../styles/global.css";

const InterviewFinishPage = () => {
  const navigate = useNavigate();

  return (
    <main className="interview-finish-page">
      <section className="interview-finish-card" role="status">
        <div className="interview-finish-icon">
          <CheckCircle2 size={30} />
        </div>
        <p className="preparation-eyebrow">INTERVIEW SUBMITTED</p>
        <h1>Thank you for completing the interview.</h1>
        <p>
          Your answers have been securely saved for the recruiting team.
          No interview result is shown here.
        </p>
        <div className="interview-finish-actions">
          <button
            type="button"
            className="preparation-primary-button"
            onClick={() => navigate("/candidate/profile", { replace: true })}
          >
            Return to candidate profile
          </button>
        </div>
        <div className="interview-finish-security">
          <ShieldCheck size={15} />
          Transcript and interview data are available to authorized admins.
        </div>
      </section>
    </main>
  );
};

export default InterviewFinishPage;
