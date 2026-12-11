import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Mic } from "lucide-react";
import StartInterviewDialog from "./StartInterviewDialog";
import "../../styles/CandidateWorkspace.css";

const StartInterviewAction = ({ label = "Start Interview" }) => {
  const [dialogOpen, setDialogOpen] = useState(false);
  const navigate = useNavigate();

  const handleProceed = async (resume) => {
    if (!resume?.id) {
      throw new Error("Please select a valid resume.");
    }

    // Save the selected resume for the interview page.
    sessionStorage.setItem("current_resume_id", resume.id);
    sessionStorage.setItem(
      "current_resume_name",
      resume.file_name || ""
    );

    setDialogOpen(false);

    navigate("/interview", {
      state: {
        resumeId: resume.id,
        resumeName: resume.file_name || "",
      },
    });
  };

  return (
    <>
      <button
        type="button"
        className="cw-start"
        onClick={() => setDialogOpen(true)}
      >
        <Mic size={19} />
        {label}
        <ArrowRight size={18} />
      </button>

      <StartInterviewDialog
        open={dialogOpen}
        onClose={() => setDialogOpen(false)}
        onProceed={handleProceed}
      />
    </>
  );
};

export default StartInterviewAction;