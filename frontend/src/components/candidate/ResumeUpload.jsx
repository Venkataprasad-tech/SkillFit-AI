
import { useRef, useState } from "react";
import { FileUp, FileText, CheckCircle2 } from "lucide-react";
import { uploadResume } from "../../services/resumeService";
import "../../styles/candidate-profile.css";

const MAX_SIZE = 5 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"];

// Convert backend/API errors into readable text for React.
const getErrorMessage = (error) => {
  const detail = error?.response?.data?.detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const field = item.loc?.slice(1).join(".");
        const message = item.msg || "Invalid request";

        return field ? `${field}: ${message}` : message;
      })
      .join(" ");
  }

  if (typeof detail === "string") {
    return detail;
  }

  if (typeof error?.message === "string") {
    return error.message;
  }

  return "Unable to upload the resume. Please try again.";
};

const ResumeUpload = ({ onUploaded }) => {
  const [file, setFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [uploadedResume, setUploadedResume] = useState(null);

  const fileInputRef = useRef(null);

  const handleFileChange = (event) => {
    const selected = event.target.files?.[0];

    setError("");
    setSuccess("");
    setUploadedResume(null);
    setProgress(0);

    if (!selected) {
      setFile(null);
      return;
    }

    const extension = selected.name
      .slice(selected.name.lastIndexOf("."))
      .toLowerCase();

    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      setFile(null);
      setError("Choose a PDF, DOCX, or TXT file.");

      event.target.value = "";
      return;
    }

    if (selected.size > MAX_SIZE) {
      setFile(null);
      setError("The maximum file size is 5 MB.");

      event.target.value = "";
      return;
    }

    if (selected.size === 0) {
      setFile(null);
      setError("The selected file is empty.");

      event.target.value = "";
      return;
    }

    setFile(selected);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!file || isUploading) {
      return;
    }

    setIsUploading(true);
    setError("");
    setSuccess("");
    setProgress(0);

    try {
      const result = await uploadResume(file, setProgress);

      setUploadedResume(result);
      setSuccess("Resume uploaded and text extracted successfully.");
      setFile(null);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }

      if (typeof onUploaded === "function") {
        await onUploaded(result);
      }
    } catch (error) {
  const responseData = error?.response?.data;

  console.error(
    "Resume upload failed:",
    JSON.stringify(responseData, null, 2)
  );

  setError(getErrorMessage(error));
} finally {
      setIsUploading(false);
    }
  };

  return (
    <section className="resume-upload">
      <div className="resume-upload__heading">
        <div className="resume-upload__icon">
          <FileUp size={22} />
        </div>

        <div>
          <h3>Upload your resume</h3>
          <p>
            Add your resume to help personalize your AI interview.
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit}>
        <label
          htmlFor="candidate-resume"
          className="resume-upload__label"
        >
          Select a resume
        </label>

        <input
          ref={fileInputRef}
          id="candidate-resume"
          className="resume-upload__input"
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={handleFileChange}
          disabled={isUploading}
        />

        <p className="resume-upload__hint">
          PDF, DOCX, or TXT · Maximum 5 MB
        </p>

        {file && (
          <div className="resume-upload__selected">
            <FileText size={18} />
            <span>{file.name}</span>
          </div>
        )}

        {isUploading && (
          <div
            className="resume-upload__progress"
            role="progressbar"
            aria-valuenow={progress}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Resume upload progress"
          >
            <div
              className="resume-upload__progress-bar"
              style={{ width: `${progress}%` }}
            />
          </div>
        )}

        {error && (
          <p
            className="resume-upload__message resume-upload__message--error"
            role="alert"
          >
            {error}
          </p>
        )}

        {success && (
          <p
            className="resume-upload__message resume-upload__message--success"
            role="status"
          >
            <CheckCircle2 size={17} />
            {success}
          </p>
        )}

        {uploadedResume && (
          <p className="resume-upload__hint">
            Processing status: {uploadedResume.status}
          </p>
        )}

        <button
          type="submit"
          className="profile-editor__button profile-editor__button--primary"
          disabled={!file || isUploading}
        >
          {isUploading ? "Uploading..." : "Upload Resume"}
        </button>
      </form>
    </section>
  );
};

export default ResumeUpload;
