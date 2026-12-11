import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  BarChart3,
  Briefcase,
  CalendarDays,
  ClipboardCheck,
  FileText,
  Languages,
  LoaderCircle,
  LogOut,
  MapPin,
  MousePointerClick,
  Phone,
  RefreshCw,
  Search,
  Sparkles,
  UserRound,
  UsersRound,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import {
  evaluateInterview,
  getAdminResume,
  getCandidate,
  getCandidates,
  getCompletedInterview,
  getCompletedInterviews,
  retryFailedEvaluations,
  updateCandidateStatus,
  approveCandidateReport,
  getResultDeliveryState,
  previewResultEmail,
  sendCandidateResults,
} from "../services/adminService";
import "../styles/global.css";
import "../styles/AdminWorkspace.css";

const SECTIONS = [
  { id: "interviews", label: "Interviews", icon: ClipboardCheck },
  { id: "candidates", label: "Candidates", icon: UsersRound },
  { id: "reports", label: "Evaluation reports", icon: BarChart3 },
];

// Timestamps without a timezone are UTC, so add "Z" before parsing.
const formatDate = (value) => {
  if (!value) return "Not available";
  const text = String(value).trim();
  const date = new Date(
    /(Z|[+-]\d{2}:?\d{2})$/i.test(text) ? text : `${text}Z`
  );
  return Number.isNaN(date.getTime()) ? "Not available" : date.toLocaleString();
};

const formatLabel = (value) =>
  String(value || "")
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

const getInitial = (name) =>
  String(name || "A").trim().charAt(0).toUpperCase() || "A";

const getStatusTone = (status) => {
  const value = String(status || "").toUpperCase();
  if (["COMPLETED", "ACTIVE", "SENT", "APPROVED"].includes(value)) return "good";
  if (["PARTIAL", "IN_PROGRESS", "PENDING", "NOT_SENT"].includes(value)) return "warn";
  if (["FAILED", "INACTIVE", "EXPIRED"].includes(value)) return "bad";
  return "";
};

const fetchWorkspaceData = async () => {
  const [interviewData, candidateData] = await Promise.all([
    getCompletedInterviews(),
    getCandidates(),
  ]);
  return {
    interviews: Array.isArray(interviewData) ? interviewData : [],
    candidates: Array.isArray(candidateData) ? candidateData : [],
  };
};

const AdminDashboard = () => {
  const navigate = useNavigate();
  const { logout, user } = useAuth();
  const [section, setSection] = useState("interviews");
  const [interviews, setInterviews] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [selected, setSelected] = useState(null);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [selectedResume, setSelectedResume] = useState(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");

  const completedCount = useMemo(
    () => interviews.filter((interview) => interview.status === "completed").length,
    [interviews]
  );
  const reportCount = useMemo(
    () => interviews.filter((interview) => interview.evaluation_report).length,
    [interviews]
  );

  const loadWorkspace = async () => {
    try {
      const workspace = await fetchWorkspaceData();
      setInterviews(workspace.interviews);
      setCandidates(workspace.candidates);
      setError("");
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          "Unable to load the administrator workspace."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const workspace = await fetchWorkspaceData();
        if (active) {
          setInterviews(workspace.interviews);
          setCandidates(workspace.candidates);
        }
      } catch (requestError) {
        if (active) {
          setError(
            requestError?.response?.data?.detail ||
              "Unable to load the administrator workspace."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, []);

  const openInterview = async (interviewId) => {
    setDetailLoading(true);
    setSelected(null);
    setSelectedCandidate(null);
    setSelectedResume(null);
    setError("");
    try {
      const interview = await getCompletedInterview(interviewId);
      setSelected(interview);
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          "Unable to load interview details."
      );
    } finally {
      setDetailLoading(false);
    }
  };

  const openCandidate = async (candidateId) => {
    setDetailLoading(true);
    setSelected(null);
    setSelectedCandidate(null);
    setSelectedResume(null);
    setError("");
    try {
      setSelectedCandidate(await getCandidate(candidateId));
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          "Unable to load candidate details."
      );
    } finally {
      setDetailLoading(false);
    }
  };

  const handleEvaluate = async () => {
    if (!selected) return;
    setActionLoading(true);
    setError("");
    try {
      await evaluateInterview(selected.id);
      setSelected(await getCompletedInterview(selected.id));
      await loadWorkspace();
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          "Unable to evaluate this interview."
      );
    } finally {
      setActionLoading(false);
    }
  };

  const handleRetryFailed = async () => {
    if (!selected) return;
    setActionLoading(true);
    setError("");
    try {
      await retryFailedEvaluations(selected.id);
      setSelected(await getCompletedInterview(selected.id));
      await loadWorkspace();
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          "Unable to retry the failed question evaluations."
      );
    } finally {
      setActionLoading(false);
    }
  };

  const handleCandidateStatus = async () => {
    if (!selectedCandidate) return;
    setActionLoading(true);
    setError("");
    try {
      const result = await updateCandidateStatus(
        selectedCandidate.id,
        !selectedCandidate.is_active
      );
      setSelectedCandidate((current) => ({
        ...current,
        is_active: result.is_active,
      }));
      setCandidates((current) =>
        current.map((candidate) =>
          candidate.id === result.id
            ? { ...candidate, is_active: result.is_active }
            : candidate
        )
      );
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          "Unable to update candidate status."
      );
    } finally {
      setActionLoading(false);
    }
  };

  const openResume = async (resumeId) => {
    setDetailLoading(true);
    setSelectedResume(null);
    setError("");
    try {
      setSelectedResume(await getAdminResume(resumeId));
    } catch (requestError) {
      setError(
        requestError?.response?.data?.detail ||
          "Unable to load the resume."
      );
    } finally {
      setDetailLoading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate("/admin/login", { replace: true });
  };

  const needle = query.trim().toLowerCase();

  const sectionInterviews = interviews.filter((interview) => {
    if (section === "reports" && !interview.evaluation_report) return false;
    if (!needle) return true;
    return [
      interview.candidate?.full_name,
      interview.candidate?.email,
      interview.role,
    ].some((field) => String(field || "").toLowerCase().includes(needle));
  });

  const filteredCandidates = candidates.filter((candidate) => {
    if (!needle) return true;
    return [candidate.full_name, candidate.email].some((field) =>
      String(field || "").toLowerCase().includes(needle)
    );
  });

  const adminName = user?.full_name || user?.email || "Administrator";
  const currentSection = SECTIONS.find((item) => item.id === section);
  const listCount =
    section === "candidates" ? filteredCandidates.length : sectionInterviews.length;

  return (
    <main className="aw-page">
      {/* ---------- Header (same style as the Interview pages) ---------- */}
      <header className="aw-header">
        <div className="aw-brand">
          <div className="aw-brand__mark">
            <Sparkles size={20} />
          </div>
          <div>
            <div className="aw-brand__name">
              Skill<span>Fit</span> AI
            </div>
            <div className="aw-brand__tagline">Recruiter workspace</div>
          </div>
        </div>

        <nav className="aw-nav" aria-label="Admin navigation">
          {SECTIONS.map(({ id, label, icon: Icon }) => (
            <button
              type="button"
              key={id}
              className={`aw-nav__item ${section === id ? "aw-nav__item--active" : ""}`}
              onClick={() => {
                setSection(id);
                setSelected(null);
                setSelectedCandidate(null);
                setSelectedResume(null);
                setError("");
                setQuery("");
              }}
            >
              <Icon size={16} />
              {label}
            </button>
          ))}
        </nav>

        <div className="aw-header__right">
          <div className="aw-user">
            <span className="aw-user__avatar">{getInitial(adminName)}</span>
            <span>{adminName}</span>
          </div>
          <button
            type="button"
            className="aw-icon-btn"
            onClick={() => {
              setLoading(true);
              void loadWorkspace();
            }}
            disabled={loading}
            aria-label="Refresh workspace"
            title="Refresh"
          >
            <RefreshCw size={16} className={loading ? "aw-spin" : ""} />
          </button>
          <button
            type="button"
            className="aw-icon-btn aw-icon-btn--danger"
            onClick={handleLogout}
          >
            <LogOut size={16} />
            Sign out
          </button>
        </div>
      </header>

      <div className="aw-container">
        {/* ---------- Title + search ---------- */}
        <div className="aw-title">
          <div>
            <p className="aw-eyebrow">ADMIN WORKSPACE</p>
            <h1>{currentSection?.label}</h1>
          </div>
          <label className="aw-search">
            <Search size={17} />
            <input
              type="search"
              placeholder={
                section === "candidates"
                  ? "Search candidates by name or email"
                  : "Search by candidate or role"
              }
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              aria-label="Search"
            />
          </label>
        </div>

        {/* ---------- KPIs ---------- */}
        <div className="aw-kpis">
          <div className="aw-kpi">
            <span className="aw-kpi__icon">
              <UsersRound size={22} />
            </span>
            <div>
              <span>Candidates</span>
              <strong>{candidates.length}</strong>
            </div>
          </div>
          <div className="aw-kpi">
            <span className="aw-kpi__icon">
              <ClipboardCheck size={22} />
            </span>
            <div>
              <span>Completed interviews</span>
              <strong>{completedCount}</strong>
            </div>
          </div>
          <div className="aw-kpi">
            <span className="aw-kpi__icon">
              <BarChart3 size={22} />
            </span>
            <div>
              <span>AI reports ready</span>
              <strong>{reportCount}</strong>
            </div>
          </div>
        </div>

        {error && (
          <div className="aw-error" role="alert">
            {error}
          </div>
        )}

        <div className="aw-grid">
          {/* ---------- List ---------- */}
          <section
            className="aw-list"
            aria-label={section === "candidates" ? "Candidate list" : "Interview list"}
          >
            {loading ? (
              <div className="aw-state">
                <LoaderCircle size={24} className="aw-spin" />
                Loading workspace…
              </div>
            ) : section === "candidates" ? (
              filteredCandidates.length === 0 ? (
                <div className="aw-state">
                  {candidates.length === 0
                    ? "No candidates have registered."
                    : "No candidates match your search."}
                </div>
              ) : (
                <>
                  <p className="aw-list__count">{listCount} candidates</p>
                  {filteredCandidates.map((candidate) => (
                    <button
                      type="button"
                      key={candidate.id}
                      className={`aw-row ${
                        selectedCandidate?.id === candidate.id ? "aw-row--active" : ""
                      }`}
                      onClick={() => openCandidate(candidate.id)}
                    >
                      <div className="aw-row__avatar">
                        <UserRound size={19} />
                      </div>
                      <div className="aw-row__main">
                        <strong>{candidate.full_name}</strong>
                        <span>{candidate.email}</span>
                      </div>
                      <div className="aw-row__meta">
                        <strong>{candidate.interview_count} interviews</strong>
                        <span
                          className={`aw-pill aw-pill--${
                            candidate.is_active ? "good" : "bad"
                          }`}
                        >
                          {candidate.is_active ? "Active" : "Inactive"}
                        </span>
                      </div>
                    </button>
                  ))}
                </>
              )
            ) : sectionInterviews.length === 0 ? (
              <div className="aw-state">
                {section === "reports"
                  ? "No evaluation reports are available yet."
                  : interviews.length === 0
                    ? "No interviews are available."
                    : "No interviews match your search."}
              </div>
            ) : (
              <>
                <p className="aw-list__count">{listCount} records</p>
                {sectionInterviews.map((interview) => (
                  <button
                    type="button"
                    key={interview.id}
                    className={`aw-row ${selected?.id === interview.id ? "aw-row--active" : ""}`}
                    onClick={() => openInterview(interview.id)}
                  >
                    <div className="aw-row__avatar">
                      <UserRound size={19} />
                    </div>
                    <div className="aw-row__main">
                      <strong>{interview.candidate.full_name}</strong>
                      <span>
                        {interview.role} · {String(interview.status).replaceAll("_", " ")}
                      </span>
                    </div>
                    <div className="aw-row__meta">
                      <strong>
                        {interview.evaluation_report?.overall_score != null
                          ? `${interview.evaluation_report.overall_score}/100`
                          : interview.evaluation_status === "PARTIAL"
                            ? "Partial evaluation"
                            : `${interview.answered_questions} answers`}
                      </strong>
                      <small>
                        {formatLabel(interview.evaluation_status || "NOT_EVALUATED")}
                        {" · "}
                        {formatDate(interview.completed_at || interview.started_at)}
                      </small>
                    </div>
                  </button>
                ))}
              </>
            )}
          </section>

          {/* ---------- Detail ---------- */}
          <section className="aw-detail" aria-live="polite">
            {detailLoading ? (
              <div className="aw-state">
                <LoaderCircle size={24} className="aw-spin" />
                Loading review…
              </div>
            ) : selected ? (
              <InterviewReview
                interview={selected}
                actionLoading={actionLoading}
                onEvaluate={handleEvaluate}
                onRetryFailed={handleRetryFailed}
                onOpenCandidate={() => openCandidate(selected.candidate.id)}
              />
            ) : selectedCandidate ? (
              <CandidateReview
                candidate={selectedCandidate}
                selectedResume={selectedResume}
                actionLoading={actionLoading}
                onToggleStatus={handleCandidateStatus}
                onOpenResume={openResume}
                onOpenInterview={openInterview}
              />
            ) : (
              <div className="aw-empty">
                <div className="aw-empty__icon">
                  <MousePointerClick size={30} />
                </div>
                <h3>Nothing selected yet</h3>
                <p>
                  Select a {section === "candidates" ? "candidate" : "record"} to review
                  details, transcripts, and performance reports.
                </p>
              </div>
            )}
          </section>
        </div>
      </div>
    </main>
  );
};

const SCORE_RING = 2 * Math.PI * 44;

const InterviewReview = ({
  interview,
  actionLoading,
  onEvaluate,
  onRetryFailed,
  onOpenCandidate,
}) => {
  const report = interview.evaluation_report;
  const hasFailedQuestions = report?.question_evaluations?.some(
    (item) => item.status === "FAILED"
  );
  const evaluationComplete = interview.evaluation_status === "COMPLETED";
  const overall = Number(report?.overall_score);
  const ringOffset = SCORE_RING * (1 - Math.min(Math.max(overall || 0, 0), 100) / 100);

  return (
    <div className="aw-review">
      <div className="aw-hero">
        <div className="aw-hero__id">
          <span className="aw-hero__avatar">{getInitial(interview.candidate.full_name)}</span>
          <div>
            <p className="aw-eyebrow">
              {String(interview.status).replaceAll("_", " ")} interview
            </p>
            <h2>{interview.candidate.full_name}</h2>
            <span className="aw-hero__email">{interview.candidate.email}</span>
          </div>
        </div>
        <div className="aw-hero__actions">
          <span className="aw-role">{interview.role}</span>
          <button type="button" className="aw-btn aw-btn--ghost" onClick={onOpenCandidate}>
            <UserRound size={16} /> View candidate profile
          </button>
        </div>
      </div>

      {interview.status === "completed" && (
        <section className="aw-section">
          <div className="aw-section__head">
            <div>
              <p className="aw-eyebrow">STAGE 10 · 11</p>
              <h3>Evaluation & performance report</h3>
            </div>
            <div className="aw-hero__actions">
              {hasFailedQuestions && (
                <button
                  type="button"
                  className="aw-btn aw-btn--ghost"
                  onClick={onRetryFailed}
                  disabled={actionLoading}
                >
                  Retry failed questions
                </button>
              )}
              <button
                type="button"
                className="aw-btn aw-btn--primary"
                onClick={onEvaluate}
                disabled={actionLoading}
              >
                <Sparkles size={16} />
                {actionLoading
                  ? "Evaluating…"
                  : report
                    ? "Regenerate evaluation"
                    : "Evaluate with AI"}
              </button>
            </div>
          </div>

          {report ? (
            <>
              {evaluationComplete && report.overall_score != null ? (
                <div className="aw-score">
                  <div className="aw-score__ring">
                    <svg viewBox="0 0 100 100" aria-hidden="true">
                      <circle className="aw-score__track" cx="50" cy="50" r="44" />
                      <circle
                        className="aw-score__value"
                        cx="50"
                        cy="50"
                        r="44"
                        strokeDasharray={SCORE_RING}
                        strokeDashoffset={ringOffset}
                      />
                    </svg>
                    <div className="aw-score__label">
                      <strong>{report.overall_score}</strong>
                      <small>/100</small>
                    </div>
                  </div>
                  <p>{report.final_assessment}</p>
                </div>
              ) : (
                <div className="aw-score">
                  <div>
                    <strong>Partial evaluation — final score unavailable.</strong>
                    <p className="aw-warning">{report.final_assessment}</p>
                  </div>
                </div>
              )}

              <p className="aw-note">
                AI-generated evidence summary. Review the answer transcripts before
                approving a candidate performance report.
              </p>

              <div className="aw-dims">
                {Object.entries(report.dimension_scores || {}).map(([name, detail]) => {
                  const value = typeof detail === "object" ? detail.score : detail;
                  const hasValue = value !== null && value !== undefined;
                  return (
                    <div className="aw-dim" key={name}>
                      <div className="aw-dim__top">
                        <span>{formatLabel(name)}</span>
                        <strong>{hasValue ? `${value}/5` : "Insufficient evidence"}</strong>
                      </div>
                      {hasValue && (
                        <div className="aw-bar">
                          <i style={{ width: `${(Number(value) / 5) * 100}%` }} />
                        </div>
                      )}
                      {typeof detail === "object" && detail.explanation && (
                        <small>{detail.explanation}</small>
                      )}
                    </div>
                  );
                })}
              </div>

              {report.question_evaluations?.length > 0 && (
                <>
                  <h4 className="aw-subhead">Question-wise evaluation</h4>
                  {report.question_evaluations.map((item) => (
                    <article className="aw-eval" key={item.question_id}>
                      <strong>{item.question_text}</strong>
                      <p>
                        <b>Status:</b> {formatLabel(item.status || "completed")}
                      </p>
                      <p>
                        <b>Candidate answer:</b>{" "}
                        {item.candidate_answer || "No transcript captured."}
                      </p>
                      <p>
                        <b>Assessment:</b> {item.explanation}
                      </p>
                      <p>
                        <b>Evidence:</b> {item.evidence_excerpt}
                      </p>
                      {item.uncertainty_warning && (
                        <p className="aw-warning">{item.uncertainty_warning}</p>
                      )}
                      {item.error_message && (
                        <p className="aw-warning">{item.error_message}</p>
                      )}
                      <small>
                        Correctness {item.correctness_score ?? "—"}/5 · Technical{" "}
                        {item.technical_knowledge_assessment?.score ?? "—"}/5 · Reasoning{" "}
                        {item.reasoning_assessment?.score ?? "—"}/5 · Communication{" "}
                        {item.communication_assessment?.score ?? "—"}/5
                      </small>
                      <p>
                        <b>Suggested improvement:</b> {item.suggested_improvement}
                      </p>
                    </article>
                  ))}
                </>
              )}

              {Object.keys(report.skill_scores || {}).length > 0 && (
                <>
                  <h4 className="aw-subhead">Skill-wise scores</h4>
                  <div className="aw-skills">
                    {Object.entries(report.skill_scores).map(([skill, score]) => (
                      <div key={skill}>
                        <span>{skill}</span>
                        <strong>{score}/10</strong>
                      </div>
                    ))}
                  </div>
                </>
              )}

              <div className="aw-columns">
                <div>
                  <h4>Strengths</h4>
                  <ul>
                    {report.strengths?.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h4>Areas to improve or validate</h4>
                  <ul>
                    {report.improvement_areas?.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </>
          ) : (
            <p className="aw-note">
              Run the AI evaluator to score correctness, technical knowledge, reasoning,
              communication, and skill matching using evidence from the transcript.
            </p>
          )}
        </section>
      )}

      {report && interview.status === "completed" && (
        <ResultSharingPanel interview={interview} />
      )}

      {interview.resume && (
        <details className="aw-details">
          <summary>
            <FileText size={16} /> Resume used for this interview:{" "}
            {interview.resume.file_name}
          </summary>
          <pre>
            {interview.resume.extracted_text || "No extracted resume text is available."}
          </pre>
        </details>
      )}

      <section className="aw-section">
        <div className="aw-section__head">
          <div>
            <p className="aw-eyebrow">INTERVIEW RECORD</p>
            <h3>Transcript & answer review</h3>
          </div>
          <span className="aw-section__count">{interview.responses.length} responses</span>
        </div>

        <div className="aw-transcript">
          {interview.responses.map((item) => (
            <article
              className="aw-turn"
              key={`${item.question_index}-${item.question_text}`}
            >
              <div className="aw-turn__q">
                <span className="aw-turn__num">Q{item.question_index}</span>
                <strong>{item.question_text}</strong>
              </div>
              <p className="aw-turn__a">
                {item.response_text || "No transcript captured."}
              </p>
              {item.evaluation && (
                <div className="aw-turn__eval">
                  <strong>AI answer score: {item.score ?? "—"}/10</strong>
                  <span>{item.evaluation.final_evaluation}</span>
                  {!!item.evaluation.strengths?.length && (
                    <span>Strengths: {item.evaluation.strengths.join("; ")}</span>
                  )}
                  {!!item.evaluation.skill_gaps?.length && (
                    <span>Gaps: {item.evaluation.skill_gaps.join("; ")}</span>
                  )}
                </div>
              )}
            </article>
          ))}
          {interview.responses.length === 0 && (
            <div className="aw-state">No submitted answers are available.</div>
          )}
        </div>
      </section>
    </div>
  );
};

const ResultSharingPanel = ({ interview }) => {
  const [state, setState] = useState(null);
  const [emailPreview, setEmailPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  const refresh = useCallback(async () => {
    try {
      setState(await getResultDeliveryState(interview.id));
    } catch (error) {
      setMessage(
        error?.response?.data?.detail || "Unable to load result-sharing status."
      );
    }
  }, [interview.id]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const run = async (action) => {
    setBusy(true);
    setMessage("");
    try {
      await action();
      await refresh();
    } catch (error) {
      setMessage(
        error?.response?.data?.detail ||
          "Unable to complete this result-sharing action."
      );
    } finally {
      setBusy(false);
    }
  };

  const delivery = state?.email_delivery;
  const deliveryStatus = delivery?.status || "NOT_SENT";

  return (
    <section className="aw-section">
      <div className="aw-section__head">
        <div>
          <p className="aw-eyebrow">STAGE 11</p>
          <h3>Candidate result sharing</h3>
        </div>
        <span className={`aw-pill aw-pill--${getStatusTone(deliveryStatus)}`}>
          {formatLabel(deliveryStatus)}
        </span>
      </div>

      <div className="aw-share-grid">
        <div>
          <span>Recipient</span>
          <strong>
            {state?.recipient_email || interview.candidate.email}
            {state && !state.recipient_verified && " (email is not verified)"}
          </strong>
        </div>
        <div>
          <span>Report</span>
          <strong>
            {state?.report
              ? `Approved (version ${state.report.version})`
              : "Awaiting admin approval"}
          </strong>
        </div>
        <div>
          <span>Email</span>
          <strong>{formatLabel(deliveryStatus)}</strong>
        </div>
      </div>

      {delivery?.sent_at && (
        <p className="aw-note">Sent: {formatDate(delivery.sent_at)}</p>
      )}
      {delivery?.error_detail && (
        <p className="aw-warning">Email error: {delivery.error_detail}</p>
      )}

      {state?.preview && (
        <details className="aw-details">
          <summary>Preview candidate-facing report</summary>
          <p>{state.preview.evaluation_summary}</p>
          <p>
            <b>Overall score:</b> {state.preview.overall_score}/100
          </p>
        </details>
      )}

      <div className="aw-actions">
        <button
          type="button"
          className="aw-btn aw-btn--primary"
          disabled={busy || !state?.evaluation_complete}
          onClick={() => run(() => approveCandidateReport(interview.id))}
        >
          {state?.report ? "Report approved" : "Approve report for release"}
        </button>
        <button
          type="button"
          className="aw-btn aw-btn--ghost"
          disabled={busy || !state?.report}
          onClick={() =>
            run(async () => setEmailPreview(await previewResultEmail(interview.id)))
          }
        >
          Preview email
        </button>
        <button
          type="button"
          className="aw-btn aw-btn--ghost"
          disabled={
            busy || !state?.report || !state?.recipient_verified || delivery?.status === "SENT"
          }
          onClick={() => run(() => sendCandidateResults(interview.id))}
        >
          Send results
        </button>
        <button
          type="button"
          className="aw-btn aw-btn--ghost"
          disabled={busy || !state?.report || !state?.recipient_verified}
          onClick={() => run(() => sendCandidateResults(interview.id, true))}
        >
          Resend
        </button>
      </div>

      {emailPreview && (
        <details open className="aw-details" style={{ marginTop: 14 }}>
          <summary>Email preview · {emailPreview.subject}</summary>
          <p>To: {emailPreview.recipient_email}</p>
          <pre>{emailPreview.text}</pre>
        </details>
      )}
      {message && <p className="aw-warning">{message}</p>}
    </section>
  );
};

const CandidateReview = ({
  candidate,
  selectedResume,
  actionLoading,
  onToggleStatus,
  onOpenResume,
  onOpenInterview,
}) => (
  <div className="aw-review">
    <div className="aw-hero">
      <div className="aw-hero__id">
        <span className="aw-hero__avatar">{getInitial(candidate.full_name)}</span>
        <div>
          <p className="aw-eyebrow">CANDIDATE PROFILE</p>
          <h2>{candidate.full_name}</h2>
          <span className="aw-hero__email">{candidate.email}</span>
        </div>
      </div>
      <div className="aw-hero__actions">
        <span className={`aw-pill aw-pill--${candidate.is_active ? "good" : "bad"}`}>
          {candidate.is_active ? "Active" : "Inactive"}
        </span>
        <button
          type="button"
          className={`aw-btn ${candidate.is_active ? "aw-btn--danger" : "aw-btn--primary"}`}
          onClick={onToggleStatus}
          disabled={actionLoading}
        >
          {candidate.is_active ? "Deactivate candidate" : "Reactivate candidate"}
        </button>
      </div>
    </div>

    <div className="aw-facts">
      <div>
        <Phone size={18} />
        <span>
          <em className="aw-fact__label">Phone</em>
          <b className="aw-fact__value">{candidate.phone_number}</b>
        </span>
      </div>
      <div>
        <MapPin size={18} />
        <span>
          <em className="aw-fact__label">Location</em>
          <b className="aw-fact__value">{candidate.district}</b>
        </span>
      </div>
      <div>
        <Briefcase size={18} />
        <span>
          <em className="aw-fact__label">Skill category</em>
          <b className="aw-fact__value">{candidate.skill_category}</b>
        </span>
      </div>
      <div>
        <Languages size={18} />
        <span>
          <em className="aw-fact__label">Preferred language</em>
          <b className="aw-fact__value">{candidate.preferred_language}</b>
        </span>
      </div>
      <div>
        <CalendarDays size={18} />
        <span>
          <em className="aw-fact__label">Registered</em>
          <b className="aw-fact__value">{formatDate(candidate.created_at)}</b>
        </span>
      </div>
    </div>

    <section className="aw-section">
      <div className="aw-section__head">
        <div>
          <p className="aw-eyebrow">DOCUMENTS</p>
          <h3>Resumes</h3>
        </div>
        <span className="aw-section__count">{candidate.resumes.length}</span>
      </div>
      {candidate.resumes.length ? (
        <div className="aw-file-list">
          {candidate.resumes.map((resume) => (
            <button
              type="button"
              className="aw-file"
              key={resume.id}
              onClick={() => onOpenResume(resume.id)}
            >
              <FileText size={18} />
              <span>
                <strong>{resume.file_name}</strong>
                <small>{formatDate(resume.created_at)}</small>
              </span>
            </button>
          ))}
        </div>
      ) : (
        <p className="aw-note">No resumes uploaded.</p>
      )}
      {selectedResume && (
        <details open className="aw-details" style={{ marginTop: 14 }}>
          <summary>{selectedResume.file_name} · Extracted text</summary>
          <pre>{selectedResume.extracted_text || "No extracted text is available."}</pre>
        </details>
      )}
    </section>

    <section className="aw-section">
      <div className="aw-section__head">
        <div>
          <p className="aw-eyebrow">HISTORY</p>
          <h3>Interview history</h3>
        </div>
        <span className="aw-section__count">{candidate.interviews.length}</span>
      </div>
      <div className="aw-history">
        {candidate.interviews.map((interview) => (
          <button
            type="button"
            className="aw-history__row"
            key={interview.id}
            onClick={() => onOpenInterview(interview.id)}
          >
            <span>
              <strong>{interview.role}</strong>
              <small>{formatDate(interview.completed_at || interview.started_at)}</small>
            </span>
            <span className="aw-history__score">
              {interview.evaluation_report?.overall_score != null
                ? `${interview.evaluation_report.overall_score}/100`
                : String(interview.status).replaceAll("_", " ")}
            </span>
          </button>
        ))}
      </div>
      {!candidate.interviews.length && (
        <p className="aw-note">No interviews in this candidate’s history.</p>
      )}
    </section>
  </div>
);

export default AdminDashboard;