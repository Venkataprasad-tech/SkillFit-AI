
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { FileText, Upload, X } from "lucide-react";

import {
  getMyResumes,
  uploadResume,
} from "../../services/resumeService";

const MAX_SIZE = 5 * 1024 * 1024;
const ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"];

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

  return "Something went wrong. Please try again.";
};

const StartInterviewDialog = ({
  open,
  onClose,
  onProceed,
  preferredResumeId,
}) => {
  const [resumes, setResumes] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [mode, setMode] = useState("existing");
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [uploadProgress, setUploadProgress] = useState(0);

  const fileInputRef = useRef(null);
  const submissionLock = useRef(false);

  // Fetch saved resumes whenever the dialog opens.
  useEffect(() => {
    if (!open) return undefined;

    let active = true;

    const loadResumes = async () => {
      setLoading(true);
      setError("");

      try {
        const data = await getMyResumes();

        if (!active) return;

        const safeResumes = Array.isArray(data) ? data : [];

        setResumes(safeResumes);

        setSelectedId((currentId) => {
          const preferredId = currentId || preferredResumeId;

          return safeResumes.some((resume) => resume.id === preferredId)
            ? preferredId
            : safeResumes[0]?.id || "";
        });

        setMode(safeResumes.length > 0 ? "existing" : "new");
      } catch (err) {
        if (active) {
          console.error(
            "Failed to load resumes:",
            err?.response?.data || err
          );

          setError(getErrorMessage(err));
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    loadResumes();

    return () => {
      active = false;
    };
  }, [open, preferredResumeId]);

  const resetDialog = () => {
    setError("");
    setFile(null);
    setUploadProgress(0);
    setBusy(false);
    submissionLock.current = false;

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleClose = () => {
    if (busy || submissionLock.current) return;
    resetDialog();
    onClose();
  };

  const handleFileChange = (event) => {
    const selected = event.target.files?.[0];

    setError("");
    setFile(null);
    setUploadProgress(0);

    if (!selected) return;

    const dotIndex = selected.name.lastIndexOf(".");
    const extension =
      dotIndex >= 0
        ? selected.name.slice(dotIndex).toLowerCase()
        : "";

    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      setError("Choose a PDF, DOCX, or TXT resume.");

      event.target.value = "";
      return;
    }

    if (selected.size === 0) {
      setError("The selected file is empty.");

      event.target.value = "";
      return;
    }

    if (selected.size > MAX_SIZE) {
      setError("The maximum file size is 5 MB.");

      event.target.value = "";
      return;
    }

    setFile(selected);
  };

  const handleProceed = async () => {
    if (submissionLock.current || loading || busy) return;

    setError("");

    let chosenResume = null;

    // Validate the existing-resume selection.
    if (mode === "existing") {
      chosenResume = resumes.find(
        (resume) => resume.id === selectedId
      );

      if (!chosenResume) {
        setError(
          "Select a saved resume or choose the upload-new-resume option."
        );
        return;
      }
    }

    // Validate the new-resume selection.
    if (mode === "new" && !file) {
      setError("Choose a resume file before continuing.");
      return;
    }

    submissionLock.current = true;
    setBusy(true);

    try {
      if (mode === "new") {
        setUploadProgress(0);

        // Upload the file and persist it through the existing API.
        chosenResume = await uploadResume(file, setUploadProgress);

        if (!chosenResume?.id) {
          throw new Error(
            "The upload succeeded but no resume ID was returned."
          );
        }

        // Refresh the profile's saved-resume list.
        const updatedResumes = await getMyResumes();

        setResumes(
          Array.isArray(updatedResumes) ? updatedResumes : []
        );

        setSelectedId(chosenResume.id);
        setFile(null);

        if (fileInputRef.current) {
          fileInputRef.current.value = "";
        }
      }

      if (!chosenResume?.id) {
        throw new Error("A valid resume must be selected.");
      }

      // Pass the full resume object to the parent.
      // The parent can use chosenResume.id to start the interview.
      if (typeof onProceed !== "function") {
        throw new Error(
          "Interview navigation has not been configured."
        );
      }

      await onProceed(chosenResume);
      resetDialog();
    } catch (err) {
      console.error(
        "Unable to prepare interview:",
        err?.response?.data || err
      );

      setError(getErrorMessage(err));
    } finally {
      submissionLock.current = false;
      setBusy(false);
    }
  };

  if (!open) return null;

  const canContinue =
    !loading &&
    !busy &&
    (mode === "existing"
      ? resumes.some((resume) => resume.id === selectedId)
      : Boolean(file));

  return createPortal((
    <div
      className="interview-dialog__backdrop"
      onMouseDown={(event) => {
        if (
          event.target === event.currentTarget &&
          !busy
        ) {
          handleClose();
        }
      }}
    >
      <section
        className="interview-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="interview-dialog-title"
      >
        <button
          type="button"
          className="interview-dialog__close"
          onClick={handleClose}
          disabled={busy}
          aria-label="Close dialog"
        >
          <X size={20} />
        </button>

        <h2 id="interview-dialog-title">
          Start your AI interview
        </h2>

        <p>
          Proceed to use an existing resume in your profile
          or upload a new resume.
        </p>

        {loading ? (
          <p>Loading your saved resumes...</p>
        ) : (
          <>
            {/* Existing resume option */}
            <label className="interview-dialog__option">
              <input
                type="radio"
                name="resume-mode"
                value="existing"
                checked={mode === "existing"}
                onChange={() => {
                  setMode("existing");
                  setError("");
                }}
                disabled={resumes.length === 0 || busy}
              />

              <span>
                <strong>Use existing resume</strong>
                <small>
                  Select a resume already saved in your profile.
                </small>
              </span>
            </label>

            {mode === "existing" && (
              <div className="interview-dialog__resume-list">
                {resumes.length === 0 ? (
                  <p>
                    No saved resumes. Choose the upload option.
                  </p>
                ) : (
                  resumes.map((resume) => (
                    <label
                      className="interview-dialog__resume"
                      key={resume.id}
                    >
                      <input
                        type="radio"
                        name="selected-resume"
                        checked={selectedId === resume.id}
                        onChange={() => {
                          setSelectedId(resume.id);
                          setError("");
                        }}
                        disabled={busy}
                      />

                      <FileText size={19} />

                      <span>{resume.file_name}</span>
                    </label>
                  ))
                )}
              </div>
            )}

            {/* Upload new resume option */}
            <label className="interview-dialog__option">
              <input
                type="radio"
                name="resume-mode"
                value="new"
                checked={mode === "new"}
                onChange={() => {
                  setMode("new");
                  setError("");
                }}
                disabled={busy}
              />

              <span>
                <strong>Upload new resume</strong>
                <small>
                  Upload a new PDF, DOCX, or TXT file.
                </small>
              </span>
            </label>

            {mode === "new" && (
              <div className="interview-dialog__upload">
                <Upload size={20} />

                <div>
                  <label htmlFor="interview-resume-file">
                    Choose resume file
                  </label>

                  <input
                    ref={fileInputRef}
                    id="interview-resume-file"
                    type="file"
                    accept=".pdf,.docx,.txt"
                    onChange={handleFileChange}
                    disabled={busy}
                  />
                </div>
              </div>
            )}

            {mode === "new" && file && (
              <p className="interview-dialog__file-name">
                Selected: {file.name}
              </p>
            )}

            {mode === "new" && busy && (
              <div
                className="resume-upload__progress"
                role="progressbar"
                aria-valuenow={uploadProgress}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label="Resume upload progress"
              >
                <div
                  className="resume-upload__progress-bar"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            )}
          </>
        )}

        {error && (
          <p
            className="resume-upload__message resume-upload__message--error"
            role="alert"
          >
            {error}
          </p>
        )}

        <div className="interview-dialog__actions">
          <button
            type="button"
            onClick={handleClose}
            disabled={busy}
          >
            Cancel
          </button>

          <button
            type="button"
            onClick={handleProceed}
            disabled={!canContinue}
          >
            {busy
              ? mode === "new"
                ? "Uploading / preparing..."
                : "Preparing interview..."
              : "Continue"}
          </button>
        </div>
      </section>
    </div>
  ), document.body);
};

export default StartInterviewDialog;
