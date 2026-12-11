import { useCallback, useEffect, useState } from "react";
import {
  CalendarDays,
  Clock3,
  RefreshCw,
  UserRound,
} from "lucide-react";
import { listInterviews } from "../../services/interviewService";
import "../../styles/CandidateWorkspace.css";

// Treat timestamps without a timezone as UTC so dates show correctly.
const formatDate = (value) => {
  if (!value) return "Date unavailable";

  const text = String(value).trim();
  const date = new Date(
    /(Z|[+-]\d{2}:?\d{2})$/i.test(text) ? text : `${text}Z`
  );

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
};

const getStatusLabel = (status) => {
  const normalized = String(status || "unknown")
    .replace(/[_-]/g, " ")
    .toLowerCase();

  return normalized.charAt(0).toUpperCase() + normalized.slice(1);
};

const getStatusClass = (status) =>
  String(status || "unknown")
    .toLowerCase()
    .replace(/[^a-z0-9_-]/g, "-")
    .replace(/_/g, "-");

const InterviewHistory = ({ onOpenInterview }) => {
  const [interviews, setInterviews] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const loadInterviews = useCallback(async () => {
    setIsLoading(true);
    setError("");

    try {
      const data = await listInterviews();
      setInterviews(data);
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Unable to load interview history. Please try again."
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadInterviews();
  }, [loadInterviews]);

  return (
    <section>
      <div className="cw-heading">
        <div>
          <h2>Interview history</h2>
          <p>View your previous and ongoing interview sessions.</p>
        </div>

        <button
          type="button"
          className="cw-btn cw-btn--ghost"
          onClick={loadInterviews}
          disabled={isLoading}
        >
          <RefreshCw size={15} className={isLoading ? "cw-spin" : ""} />
          Refresh
        </button>
      </div>

      {isLoading ? (
        <div className="cw-state" role="status">
          Loading your interviews...
        </div>
      ) : error ? (
        <div className="cw-state cw-state--error" role="alert">
          <p>{error}</p>
          <button
            type="button"
            className="cw-btn cw-btn--ghost"
            onClick={loadInterviews}
          >
            Try again
          </button>
        </div>
      ) : interviews.length === 0 ? (
        <div className="cw-empty">
          <div className="cw-empty__icon">
            <Clock3 size={26} />
          </div>
          <h3>No interviews yet</h3>
          <p>
            Your interview sessions will appear here after you create your
            first interview.
          </p>
        </div>
      ) : (
        <div className="cw-history">
          {interviews.map((interview) => {
            const statusClass = getStatusClass(interview.status);
            const total = Math.max(
              0,
              Math.min(20, Number(interview.total_questions) || 0)
            );
            const done = Math.min(
              total,
              Number(interview.current_question_index) || 0
            );
            const isActive =
              interview.status === "in_progress" ||
              interview.status === "created";

            return (
              <article
                className={`cw-interview cw-interview--${statusClass}`}
                key={interview.id}
              >
                <div className="cw-interview__main">
                  <div className="cw-interview__title">
                    <h3>{interview.title || "SkillFit AI Interview"}</h3>
                    <span className={`cw-status cw-status--${statusClass}`}>
                      {getStatusLabel(interview.status)}
                    </span>
                  </div>

                  <div className="cw-interview__meta">
                    <span>
                      <UserRound size={14} />
                      Role: {interview.role || "Not specified"}
                    </span>
                    <span>
                      <CalendarDays size={14} />
                      {formatDate(
                        interview.created_at || interview.started_at
                      )}
                    </span>
                    <span>
                      Questions: {interview.current_question_index ?? 0}
                      {" / "}
                      {interview.total_questions ?? 0}
                    </span>
                  </div>

                  {total > 0 && (
                    <div
                      className="cw-steps"
                      aria-hidden="true"
                    >
                      {Array.from({ length: total }).map((_, index) => (
                        <i
                          key={index}
                          className={index < done ? "is-on" : ""}
                        />
                      ))}
                    </div>
                  )}
                </div>

                {typeof onOpenInterview === "function" && (
                  <div className="cw-interview__action">
                    <button
                      type="button"
                      className={`cw-btn ${
                        isActive ? "cw-btn--primary" : "cw-btn--ghost"
                      }`}
                      onClick={() => onOpenInterview(interview)}
                    >
                      {isActive ? "Resume interview" : "View interview"}
                    </button>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
};

export default InterviewHistory;