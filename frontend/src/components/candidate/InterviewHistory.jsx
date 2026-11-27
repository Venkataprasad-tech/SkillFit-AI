
import { useCallback, useEffect, useState } from "react";
import { CalendarDays, Clock3, RefreshCw } from "lucide-react";
import { listInterviews } from "../../services/interviewService";
import "../../styles/candidate-profile.css";

const formatDate = (value) => {
  if (!value) return "Date unavailable";

  const date = new Date(value);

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
    <section className="candidate-history">
      <div className="candidate-history__heading">
        <div>
          <h2>Interview history</h2>
          <p>
            View your previous and ongoing interview sessions.
          </p>
        </div>

        <button
          type="button"
          className="candidate-history__refresh"
          onClick={loadInterviews}
          disabled={isLoading}
        >
          <RefreshCw size={15} />
          Refresh
        </button>
      </div>

      {isLoading ? (
        <div
          className="candidate-history__state"
          role="status"
        >
          Loading your interviews...
        </div>
      ) : error ? (
        <div
          className="candidate-history__state candidate-history__state--error"
          role="alert"
        >
          <p>{error}</p>

          <button
            type="button"
            className="candidate-history__action"
            onClick={loadInterviews}
          >
            Try again
          </button>
        </div>
      ) : interviews.length === 0 ? (
        <div className="candidate-history__empty">
          <div className="candidate-history__icon">
            <Clock3 size={25} />
          </div>

          <h3>No interviews yet</h3>

          <p>
            Your interview sessions will appear here after
            you create your first interview.
          </p>
        </div>
      ) : (
        <div className="candidate-history__list">
          {interviews.map((interview) => (
            <article
              className="candidate-history__item"
              key={interview.id}
            >
              <div className="candidate-history__item-main">
                <h3>
                  {interview.title || "SkillFit AI Interview"}
                </h3>

                <p className="candidate-history__role">
                  Role: {interview.role || "Not specified"}
                </p>

                <p className="candidate-history__date">
                  <CalendarDays size={15} />
                  {formatDate(
                    interview.created_at || interview.started_at
                  )}
                </p>

                <p className="candidate-history__questions">
                  Questions: {interview.current_question_index ?? 0}
                  {" / "}
                  {interview.total_questions ?? 0}
                </p>
              </div>

              <div className="candidate-history__item-side">
                <span
                  className={`candidate-history__status candidate-history__status--${String(
                    interview.status || "unknown"
                  )
                    .toLowerCase()
                    .replace(/[^a-z0-9_-]/g, "-")}`}
                >
                  {getStatusLabel(interview.status)}
                </span>

                {typeof onOpenInterview === "function" && (
                  <button
                    type="button"
                    className="candidate-history__action"
                    onClick={() => onOpenInterview(interview)}
                  >
                    View interview
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
};

export default InterviewHistory;
