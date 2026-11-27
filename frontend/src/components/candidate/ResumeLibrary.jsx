
import { useCallback, useEffect, useState } from "react";
import {
  FileText,
  RefreshCw,
  FileWarning,
} from "lucide-react";

import { getMyResumes } from "../../services/resumeService";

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

  const date = new Date(dateValue);

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return date.toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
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

const ResumeLibrary = () => {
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

  useEffect(() => {
    let active = true;

    const fetchResumes = async () => {
      setLoading(true);
      setError("");

      try {
        const data = await getMyResumes();

        if (!active) return;

        if (!Array.isArray(data)) {
          throw new Error(
            "The server returned an unexpected resume list."
          );
        }

        setResumes(data);
      } catch (err) {
        if (!active) return;

        console.error(
          "Unable to load resumes:",
          err?.response?.data || err
        );

        setError(getErrorMessage(err));
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    fetchResumes();

    return () => {
      active = false;
    };
  }, []);

  const handleRefresh = () => {
    if (loading || refreshing) return;
    loadResumes({ showRefresh: true });
  };

  return (
    <section
      className="resume-library"
      aria-labelledby="resume-library-title"
    >
      <div className="resume-library__heading">
        <div>
          <h3 id="resume-library-title">My Resumes</h3>
          <p>View the resumes saved to your profile.</p>
        </div>

        <button
          type="button"
          onClick={handleRefresh}
          disabled={loading || refreshing}
          aria-label="Refresh resumes"
          title="Refresh resumes"
        >
          <RefreshCw
            size={17}
            className={refreshing ? "resume-library__spin" : ""}
          />
        </button>
      </div>

      {loading && (
        <p className="resume-library__message" role="status">
          Loading your resumes...
        </p>
      )}

      {!loading && error && (
        <div
          className="resume-upload__message resume-upload__message--error"
          role="alert"
        >
          <p>{error}</p>

          <button
            type="button"
            onClick={handleRefresh}
            disabled={refreshing}
          >
            {refreshing ? "Retrying..." : "Try again"}
          </button>
        </div>
      )}

      {!loading && !error && resumes.length === 0 && (
        <div className="resume-library__empty">
          <FileWarning size={28} />

          <p>You haven't uploaded a resume yet.</p>

          <span>
            You can upload your resume when you start an AI interview.
          </span>
        </div>
      )}

      {!loading && resumes.length > 0 && (
        <div className="resume-library__list">
          {resumes.map((resume) => (
            <article
              className="resume-library__item"
              key={resume.id}
            >
              <div className="resume-library__icon">
                <FileText size={21} />
              </div>

              <div className="resume-library__details">
                <strong title={resume.file_name}>
                  {resume.file_name || "Untitled resume"}
                </strong>

                <span>
                  Uploaded {formatUploadDate(resume.created_at)}
                </span>

                <span>
                  Size: {formatFileSize(resume.file_size)}
                </span>

                <span>
                  Status: {resume.status || "Unknown"}
                </span>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
};

export default ResumeLibrary;
