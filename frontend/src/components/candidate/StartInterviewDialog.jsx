import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  ArrowRight,
  Check,
  FileText,
  FolderOpen,
  Loader2,
  ShieldCheck,
  Sparkles,
  Upload,
  X,
} from "lucide-react";

import {
  getMyResumes,
  uploadResume,
} from "../../services/resumeService";

// NOTE: all class names use the new "sfd-" namespace, so no old
// ".interview-dialog__*" CSS can override this dialog any more.
// Make sure ../../styles/InterviewDialog.css is the NEW file.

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

const getExtension = (name = "") => {
  const dotIndex = name.lastIndexOf(".");
  return dotIndex >= 0 ? name.slice(dotIndex).toLowerCase() : "";
};

const formatSize = (bytes) => {
  if (bytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

// Moves the soft "glass light" on a card to follow the pointer.
const trackPointer = (event) => {
  const rect = event.currentTarget.getBoundingClientRect();
  event.currentTarget.style.setProperty("--mx", `${event.clientX - rect.left}px`);
  event.currentTarget.style.setProperty("--my", `${event.clientY - rect.top}px`);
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
  const [dragActive, setDragActive] = useState(false);

  const fileInputRef = useRef(null);
  const submissionLock = useRef(false);
  const closeRef = useRef(() => {});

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

  // Lock page scroll and let Escape close the dialog while it is open.
  useEffect(() => {
    if (!open) return undefined;

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const onKeyDown = (event) => {
      if (event.key === "Escape") closeRef.current();
    };
    window.addEventListener("keydown", onKeyDown);

    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  const resetDialog = () => {
    setError("");
    setFile(null);
    setUploadProgress(0);
    setBusy(false);
    setDragActive(false);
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

  // Keep the latest close handler available to the Escape listener.
  // (Refs must be updated in an effect, not during render.)
  useEffect(() => {
    closeRef.current = handleClose;
  });

  // Shared validation for the file picker and drag-and-drop.
  const acceptFile = (selected) => {
    setError("");
    setFile(null);
    setUploadProgress(0);

    if (!selected) return false;

    if (!ALLOWED_EXTENSIONS.includes(getExtension(selected.name))) {
      setError("Choose a PDF, DOCX, or TXT resume.");
      return false;
    }

    if (selected.size === 0) {
      setError("The selected file is empty.");
      return false;
    }

    if (selected.size > MAX_SIZE) {
      setError("The maximum file size is 5 MB.");
      return false;
    }

    setFile(selected);
    return true;
  };

  const handleFileChange = (event) => {
    const accepted = acceptFile(event.target.files?.[0]);

    if (!accepted) {
      event.target.value = "";
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragActive(false);

    if (busy) return;

    acceptFile(event.dataTransfer?.files?.[0]);

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleRemoveFile = () => {
    if (busy) return;

    setFile(null);
    setError("");
    setUploadProgress(0);

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleProceed = async () => {
    if (submissionLock.current || loading || busy) return;

    setError("");

    let chosenResume = null;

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

    if (mode === "new" && !file) {
      setError("Choose a resume file before continuing.");
      return;
    }

    submissionLock.current = true;
    setBusy(true);

    try {
      if (mode === "new") {
        setUploadProgress(0);

        chosenResume = await uploadResume(file, setUploadProgress);

        if (!chosenResume?.id) {
          throw new Error(
            "The upload succeeded but no resume ID was returned."
          );
        }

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
      className="sfd-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !busy) {
          handleClose();
        }
      }}
    >
      <section
        className="sfd"
        role="dialog"
        aria-modal="true"
        aria-labelledby="sfd-title"
        aria-describedby="sfd-description"
      >
        {/* glowing horizon arc + light beams (decorative) */}
        <div className="sfd__sky" aria-hidden="true">
          <span className="sfd__beam sfd__beam--a" />
          <span className="sfd__beam sfd__beam--b" />
          <span className="sfd__arc" />
          <span className="sfd__arc-glow" />
        </div>

        <button
          type="button"
          className="sfd__close"
          onClick={handleClose}
          disabled={busy}
          aria-label="Close dialog"
        >
          <X size={17} />
        </button>

        {/* ---------- HEADER (centered, like the hero in the reference) ---------- */}
        <header className="sfd__header">
          <span className="sfd__pill">
            <b>Step 1 of 3</b>
            <i>
              <Sparkles size={12} />
              Choose resume
            </i>
          </span>

          <h2 id="sfd-title">
            Start your <span>AI interview</span>
          </h2>

          <p id="sfd-description">
            Pick the resume SkillFit AI should use to shape your
            questions.
          </p>
        </header>

        {/* ---------- SOURCE SWITCH ---------- */}
        <div
          className="sfd__tabs"
          data-mode={mode}
          role="radiogroup"
          aria-label="Resume source"
        >
          <span className="sfd__tabs-thumb" aria-hidden="true" />

          <label
            className={`sfd__tab ${mode === "existing" ? "is-active" : ""} ${
              resumes.length === 0 ? "is-disabled" : ""
            }`}
          >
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
            <FolderOpen size={15} />
            <span>Saved resumes</span>
            <em>{resumes.length}</em>
          </label>

          <label
            className={`sfd__tab ${mode === "new" ? "is-active" : ""}`}
          >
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
            <Upload size={15} />
            <span>Upload new</span>
          </label>
        </div>

        {/* ---------- PANEL ---------- */}
        <div className="sfd__panel" key={mode}>
          {loading ? (
            <div
              className="sfd__skeleton"
              role="status"
              aria-label="Loading your saved resumes"
            >
              <span />
              <span />
            </div>
          ) : mode === "existing" ? (
            <div
              className="sfd__cards"
              role="radiogroup"
              aria-label="Saved resumes"
            >
              {resumes.length === 0 ? (
                <p className="sfd__empty">
                  No saved resumes yet. Switch to “Upload new” to add one.
                </p>
              ) : (
                resumes.map((resume, index) => {
                  const selected = selectedId === resume.id;
                  const extension = getExtension(resume.file_name)
                    .replace(".", "")
                    .toUpperCase();

                  return (
                    <label
                      className={`sfd__card ${selected ? "is-selected" : ""}`}
                      key={resume.id}
                      style={{ "--i": index }}
                      onMouseMove={trackPointer}
                    >
                      <input
                        type="radio"
                        name="selected-resume"
                        checked={selected}
                        onChange={() => {
                          setSelectedId(resume.id);
                          setError("");
                        }}
                        disabled={busy}
                      />

                      <span className="sfd__card-top">
                        <span className="sfd__card-icon">
                          <FileText size={19} />
                        </span>

                        <span className="sfd__card-meta">
                          {extension && (
                            <span className="sfd__badge">{extension}</span>
                          )}
                          <span className="sfd__check" aria-hidden="true">
                            <Check size={13} strokeWidth={3} />
                          </span>
                        </span>
                      </span>

                      <span className="sfd__card-name">
                        {resume.file_name}
                      </span>

                      <span className="sfd__card-hint">
                        {selected ? "Selected for this interview" : "Tap to select"}
                      </span>
                    </label>
                  );
                })
              )}
            </div>
          ) : file ? (
            <div className="sfd__file">
              <span className="sfd__card-icon">
                <FileText size={19} />
              </span>

              <div className="sfd__file-info">
                <strong>{file.name}</strong>
                <span>{formatSize(file.size)} · ready to upload</span>
              </div>

              <button
                type="button"
                className="sfd__file-remove"
                onClick={handleRemoveFile}
                disabled={busy}
                aria-label="Remove selected file"
              >
                <X size={15} />
              </button>
            </div>
          ) : (
            <label
              className={`sfd__drop ${dragActive ? "is-dragging" : ""}`}
              htmlFor="sfd-resume-file"
              onMouseMove={trackPointer}
              onDragOver={(event) => {
                event.preventDefault();
                if (!busy) setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={handleDrop}
            >
              <span className="sfd__drop-icon">
                <Upload size={22} />
              </span>
              <strong>
                {dragActive ? "Drop your resume here" : "Choose resume file"}
              </strong>
              <span>or drag and drop it here</span>
              <small>PDF, DOCX or TXT · up to 5 MB</small>

              <input
                ref={fileInputRef}
                id="sfd-resume-file"
                type="file"
                accept=".pdf,.docx,.txt"
                onChange={handleFileChange}
                disabled={busy}
              />
            </label>
          )}

          {mode === "new" && busy && (
            <div
              className="sfd__progress"
              role="progressbar"
              aria-valuenow={uploadProgress}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label="Resume upload progress"
            >
              <div
                className="sfd__progress-bar"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          )}
        </div>

        {error && (
          <p className="sfd__error" role="alert">
            {error}
          </p>
        )}

        {/* ---------- FOOTER ---------- */}
        <footer className="sfd__footer">
          <div className="sfd__actions">
            <button
              type="button"
              className="sfd__cancel"
              onClick={handleClose}
              disabled={busy}
            >
              Cancel
            </button>

            <button
              type="button"
              className="sfd__continue"
              onClick={handleProceed}
              disabled={!canContinue}
            >
              {busy ? (
                <>
                  <Loader2 size={16} className="sfd__spin" />
                  {mode === "new"
                    ? "Uploading / preparing..."
                    : "Preparing interview..."}
                </>
              ) : (
                <>
                  Continue
                  <ArrowRight size={16} />
                </>
              )}
            </button>
          </div>

          <p className="sfd__privacy">
            <ShieldCheck size={14} />
            Your resume is only used for this assessment.
          </p>
        </footer>
      </section>
    </div>
  ), document.body);
};

export default StartInterviewDialog;