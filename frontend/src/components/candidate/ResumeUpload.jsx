import { useRef, useState } from "react";
import { CheckCircle2, AlertCircle, FileText, UploadCloud } from "lucide-react";
import { uploadResume } from "../../services/resumeService";
import "../../styles/CandidateWorkspace.css";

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
  const [isDragging, setIsDragging] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [uploadedResume, setUploadedResume] = useState(null);

  const fileInputRef = useRef(null);

  const resetInput = () => {
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  // Shared by the file picker and drag & drop.
  const selectFile = (selected) => {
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
      resetInput();
      return;
    }

    if (selected.size > MAX_SIZE) {
      setFile(null);
      setError("The maximum file size is 5 MB.");
      resetInput();
      return;
    }

    if (selected.size === 0) {
      setFile(null);
      setError("The selected file is empty.");
      resetInput();
      return;
    }

    setFile(selected);
  };

  const handleFileChange = (event) => {
    selectFile(event.target.files?.[0]);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setIsDragging(false);
    if (isUploading) return;
    selectFile(event.dataTransfer.files?.[0]);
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
      resetInput();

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
    <section>
      <div className="cw-heading">
        <div>
          <h2>Upload your resume</h2>
          <p>Add your resume to help personalize your AI interview.</p>
        </div>
      </div>

      <form onSubmit={handleSubmit}>
        <label
          htmlFor="candidate-resume"
          className={`cw-drop ${isDragging ? "cw-drop--over" : ""} ${
            isUploading ? "cw-drop--disabled" : ""
          }`}
          onDragOver={(event) => {
            event.preventDefault();
            if (!isUploading) setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
        >
          <span className="cw-drop__icon">
            <UploadCloud size={24} />
          </span>
          <strong>Drag & drop your resume, or click to browse</strong>
          <span>PDF, DOCX, or TXT · Maximum 5 MB</span>
          <input
            ref={fileInputRef}
            id="candidate-resume"
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={handleFileChange}
            disabled={isUploading}
          />
        </label>

        {file && (
          <div className="cw-selected">
            <FileText size={18} />
            <span>{file.name}</span>
          </div>
        )}

        {isUploading && (
          <div
            className="cw-progress"
            role="progressbar"
            aria-valuenow={progress}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Resume upload progress"
          >
            <div
              className="cw-progress__bar"
              style={{ width: `${progress}%` }}
            />
          </div>
        )}

        {error && (
          <div
            className="cw-message cw-message--error"
            role="alert"
            style={{ marginTop: 14, marginBottom: 0 }}
          >
            <AlertCircle size={17} />
            {error}
          </div>
        )}

        {success && (
          <div
            className="cw-message cw-message--success"
            role="status"
            style={{ marginTop: 14, marginBottom: 0 }}
          >
            <CheckCircle2 size={17} />
            <span>
              {success}
              {uploadedResume?.status
                ? ` Processing status: ${uploadedResume.status}`
                : ""}
            </span>
          </div>
        )}

        <div className="cw-upload__actions">
          <button
            type="submit"
            className="cw-btn cw-btn--primary"
            disabled={!file || isUploading}
          >
            {isUploading ? "Uploading..." : "Upload Resume"}
          </button>
        </div>
      </form>
    </section>
  );
};

export default ResumeUpload;