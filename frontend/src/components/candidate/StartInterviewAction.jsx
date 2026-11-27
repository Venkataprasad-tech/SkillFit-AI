
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import StartInterviewDialog from "./StartInterviewDialog";

const StartInterviewAction = () => {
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
        className="start-interview-button"
        onClick={() => setDialogOpen(true)}
      >
        Start Interview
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
