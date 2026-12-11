import { useCallback, useEffect, useState } from "react";
import { FileWarning, RefreshCw } from "lucide-react";

import { getMyResumes } from "../../services/resumeService";
import "../../styles/CandidateWorkspace.css";

const formatFileSize = (bytes) => {
  if (
    typeof bytes !== "number" ||
    !Number.isFinite(bytes) ||
    bytes < 0
  ) {
    return "Size unavailable";
  }

  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
};

const formatUploadDate = (dateValue) => {
  if (!dateValue) return "Date unavailable";

  const text = String(dateValue).trim();
  // Treat timestamps without a timezone as UTC.
  const date = new Date(
    /(Z|[+-]\d{2}:?\d{2})$/i.test(text) ? text : `${text}Z`
  );

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return date.toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
};

const getFileType = (fileName) => {
  const match = String(fileName || "").match(/\.([a-z0-9]+)$/i);
  return match ? match[1].toUpperCase().slice(0, 4) : "FILE";
};

const getErrorMessage = (error) => {
  const detail = error?.response?.data?.detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item) => item?.msg || "Invalid request")
      .join(" ");
  }

  if (typeof detail === "string") {
    return detail;
  }

  if (typeof error?.message === "string") {
    return error.message;
  }

  return "Unable to load your saved resumes. Please try again.";
};

const ResumeLibrary = ({ refreshKey = 0 }) => {
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshing, setRefreshing] = useState(false);

  const loadResumes = useCallback(async ({ showRefresh = false } = {}) => {
    if (showRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const data = await getMyResumes();

      if (!Array.isArray(data)) {
        throw new Error("The server returned an unexpected resume list.");
      }

      setResumes(data);
    } catch (err) {
      console.error(
        "Unable to load resumes:",
        err?.response?.data || err
      );

      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // Loads on mount and again whenever the parent bumps refreshKey
  // (for example after a new resume is uploaded).
  useEffect(() => {
    loadResumes();
  }, [loadResumes, refreshKey]);

  const handleRefresh = () => {
    if (loading || refreshing) return;
    loadResumes({ showRefresh: true });
  };

  return (
    <section aria-labelledby="resume-library-title">
      <div className="cw-heading">
        <div>
          <h2 id="resume-library-title">My Resumes</h2>
          <p>View the resumes saved to your profile.</p>
        </div>

        <button
          type="button"
          className="cw-btn cw-btn--ghost cw-btn--icon"
          onClick={handleRefresh}
          disabled={loading || refreshing}
          aria-label="Refresh resumes"
          title="Refresh resumes"
        >
          <RefreshCw
            size={17}
            className={refreshing ? "cw-spin" : ""}
          />
        </button>
      </div>

      {loading && (
        <div className="cw-state" role="status">
          Loading your resumes...
        </div>
      )}

      {!loading && error && (
        <div className="cw-state cw-state--error" role="alert">
          <p>{error}</p>
          <button
            type="button"
            className="cw-btn cw-btn--ghost"
            onClick={handleRefresh}
            disabled={refreshing}
          >
            {refreshing ? "Retrying..." : "Try again"}
          </button>
        </div>
      )}

      {!loading && !error && resumes.length === 0 && (
        <div className="cw-empty">
          <div className="cw-empty__icon">
            <FileWarning size={26} />
          </div>
          <h3>You haven't uploaded a resume yet.</h3>
          <p>
            Upload your resume below, or add one when you start an AI
            interview.
          </p>
        </div>
      )}

      {!loading && resumes.length > 0 && (
        <div className="cw-resume-list">
          {resumes.map((resume) => {
            const status = String(resume.status || "unknown")
              .toLowerCase()
              .replace(/[^a-z0-9_-]/g, "-");

            return (
              <article className="cw-resume" key={resume.id}>
                <div className="cw-resume__badge">
                  {getFileType(resume.file_name)}
                </div>

                <div className="cw-resume__body">
                  <strong title={resume.file_name}>
                    {resume.file_name || "Untitled resume"}
                  </strong>

                  <div className="cw-resume__meta">
                    <span>
                      Uploaded {formatUploadDate(resume.created_at)}
                    </span>
                    <span>{formatFileSize(resume.file_size)}</span>
                  </div>

                  <span className={`cw-status cw-status--${status}`}>
                    {resume.status || "Unknown"}
                  </span>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
};

export default ResumeLibrary;