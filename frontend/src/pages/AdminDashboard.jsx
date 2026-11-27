import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  BarChart3,
  ClipboardCheck,
  FileText,
  LoaderCircle,
  LogOut,
  ShieldCheck,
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
import "../styles/admin-dashboard.css";
import "../styles/global.css";

const SECTIONS = [
  { id: "interviews", label: "Interviews", icon: ClipboardCheck },
  { id: "candidates", label: "Candidates", icon: UsersRound },
  { id: "reports", label: "Evaluation reports", icon: BarChart3 },
];

const formatDate = (value) =>
  value ? new Date(value).toLocaleString() : "Not available";

const formatLabel = (value) =>
  value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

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

  const sectionInterviews = interviews.filter((interview) => {
    if (section === "reports") return Boolean(interview.evaluation_report);
    return true;
  });

  return (
    <main className="admin-dashboard-page">
      <aside className="admin-dashboard-sidebar">
        <div className="admin-dashboard-brand">
          <div className="admin-dashboard-brand__mark">
            <ShieldCheck size={20} />
          </div>
          <div>
            <strong>SkillFit AI</strong>
            <span>Recruiter workspace</span>
          </div>
        </div>
        <nav className="admin-dashboard-nav" aria-label="Admin navigation">
          {SECTIONS.map(({ id, label, icon: Icon }) => (
            <button
              type="button"
              key={id}
              className={section === id ? "is-active" : ""}
              onClick={() => {
                setSection(id);
                setSelected(null);
                setSelectedCandidate(null);
                setSelectedResume(null);
                setError("");
              }}
            >
              <Icon size={17} />
              {label}
            </button>
          ))}
        </nav>
        <div className="admin-dashboard-account">
          <span>{user?.full_name || user?.email || "Administrator"}</span>
        </div>
        <button
          type="button"
          className="admin-dashboard-logout"
          onClick={handleLogout}
        >
          <LogOut size={17} />
          Sign out
        </button>
      </aside>

      <section className="admin-dashboard-main">
        <header className="admin-dashboard-header">
          <div>
            <p>ADMIN WORKSPACE</p>
            <h1>{SECTIONS.find((item) => item.id === section)?.label}</h1>
          </div>
          <div className="admin-dashboard-header__actions">
            <span>{user?.full_name || "Administrator"}</span>
            <button
              type="button"
              className="admin-refresh-button"
              onClick={() => {
                setLoading(true);
                void loadWorkspace();
              }}
            >
              Refresh
            </button>
          </div>
        </header>

        <div className="admin-summary-strip">
          <div><span>Candidates</span><strong>{candidates.length}</strong></div>
          <div><span>Completed interviews</span><strong>{completedCount}</strong></div>
          <div><span>AI reports ready</span><strong>{reportCount}</strong></div>
        </div>

        {error && <div className="admin-dashboard-error" role="alert">{error}</div>}

        <div className="admin-dashboard-grid">
          <section
            className="admin-interview-list"
            aria-label={section === "candidates" ? "Candidate list" : "Interview list"}
          >
            {loading ? (
              <div className="admin-dashboard-state">
                <LoaderCircle size={22} className="spin-icon" />
                Loading workspace…
              </div>
            ) : section === "candidates" ? (
              candidates.length === 0 ? (
                <div className="admin-dashboard-state">No candidates have registered.</div>
              ) : (
                candidates.map((candidate) => (
                  <button
                    type="button"
                    key={candidate.id}
                    className="admin-interview-row"
                    onClick={() => openCandidate(candidate.id)}
                  >
                    <div className="admin-interview-avatar"><UserRound size={18} /></div>
                    <div className="admin-interview-row__main">
                      <strong>{candidate.full_name}</strong>
                      <span>{candidate.email}</span>
                    </div>
                    <div className="admin-interview-row__meta">
                      <span>{candidate.interview_count} interviews</span>
                      <small>{candidate.is_active ? "Active" : "Inactive"}</small>
                    </div>
                  </button>
                ))
              )
            ) : sectionInterviews.length === 0 ? (
              <div className="admin-dashboard-state">
                {section === "reports"
                  ? "No evaluation reports are available yet."
                  : "No interviews are available."}
              </div>
            ) : (
              sectionInterviews.map((interview) => (
                <button
                  type="button"
                  key={interview.id}
                  className="admin-interview-row"
                  onClick={() => openInterview(interview.id)}
                >
                  <div className="admin-interview-avatar"><UserRound size={18} /></div>
                  <div className="admin-interview-row__main">
                    <strong>{interview.candidate.full_name}</strong>
                    <span>{interview.role} · {interview.status.replaceAll("_", " ")}</span>
                  </div>
                  <div className="admin-interview-row__meta">
                    <span>
                      {interview.evaluation_report?.overall_score != null
                        ? `${interview.evaluation_report.overall_score}/100`
                        : interview.evaluation_status === "PARTIAL"
                          ? "Partial evaluation"
                          : `${interview.answered_questions} answers`}
                    </span>
                    <small>
                      {formatLabel(interview.evaluation_status || "NOT_EVALUATED")}
                      {formatDate(interview.completed_at || interview.started_at)}
                    </small>
                  </div>
                </button>
              ))
            )}
          </section>

          <section className="admin-interview-detail" aria-live="polite">
            {detailLoading ? (
              <div className="admin-dashboard-state">
                <LoaderCircle size={22} className="spin-icon" />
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
              <div className="admin-dashboard-empty">
                Select a {section === "candidates" ? "candidate" : "record"} to review
                details, transcripts, and performance reports.
              </div>
            )}
          </section>
        </div>
      </section>
    </main>
  );
};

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
  return (
    <div className="admin-review-content">
      <div className="admin-detail-heading">
        <div>
          <p>{interview.status.replaceAll("_", " ").toUpperCase()} INTERVIEW</p>
          <h2>{interview.candidate.full_name}</h2>
          <span className="admin-candidate-email">{interview.candidate.email}</span>
        </div>
        <span>{interview.role}</span>
      </div>
      <button type="button" className="admin-detail-back" onClick={onOpenCandidate}>
        <UserRound size={16} /> View candidate profile
      </button>

      {interview.status === "completed" && (
        <section className="admin-report-section">
          <div className="admin-section-heading">
            <div>
              <p>STAGE 10 · 11</p>
              <h3>Evaluation & performance report</h3>
            </div>
            <button
              type="button"
              className="admin-evaluate-button"
              onClick={onEvaluate}
              disabled={actionLoading}
            >
              {actionLoading ? "Evaluating…" : report ? "Regenerate evaluation" : "Evaluate with AI"}
            </button>
          </div>
          {hasFailedQuestions && (
            <button
              type="button"
              className="admin-evaluate-button"
              onClick={onRetryFailed}
              disabled={actionLoading}
            >
              Retry failed questions
            </button>
          )}
          {report ? (
            <>
              {evaluationComplete && report.overall_score != null ? (
                <div className="admin-overall-score">
                  <strong>{report.overall_score}<small>/100</small></strong>
                  <span>{report.final_assessment}</span>
                </div>
              ) : (
                <div className="admin-report-placeholder admin-warning">
                  <strong>Partial evaluation — final score unavailable.</strong>
                  <p>{report.final_assessment}</p>
                </div>
              )}
              <p className="admin-human-review-note">
                AI-generated evidence summary. Review the answer transcripts before approving a candidate performance report.
              </p>
              <div className="admin-score-grid">
                {Object.entries(report.dimension_scores || {}).map(([name, detail]) => {
                  const value = typeof detail === "object" ? detail.score : detail;
                  return (
                    <div className="admin-score-item" key={name}>
                      <div><span>{formatLabel(name)}</span><strong>{value ?? "Insufficient evidence"}/5</strong></div>
                      {value !== null && value !== undefined && <progress max="5" value={value} />}
                      {typeof detail === "object" && <small>{detail.explanation}</small>}
                    </div>
                  );
                })}
              </div>
              {report.question_evaluations?.length > 0 && (
                <div className="admin-skill-score-list">
                  <h4>Question-wise evaluation</h4>
                  {report.question_evaluations.map((item) => (
                    <article className="admin-question-evaluation" key={item.question_id}>
                      <strong>{item.question_text}</strong>
                      <p><b>Status:</b> {formatLabel(item.status || "completed")}</p>
                      <p><b>Candidate answer:</b> {item.candidate_answer || "No transcript captured."}</p>
                      <p><b>Assessment:</b> {item.explanation}</p>
                      <p><b>Evidence:</b> {item.evidence_excerpt}</p>
                      {item.uncertainty_warning && <p className="admin-warning">{item.uncertainty_warning}</p>}
                      {item.error_message && <p className="admin-warning">{item.error_message}</p>}
                      <small>
                        Correctness {item.correctness_score ?? "—"}/5 ·
                        Technical {item.technical_knowledge_assessment?.score ?? "—"}/5 ·
                        Reasoning {item.reasoning_assessment?.score ?? "—"}/5 ·
                        Communication {item.communication_assessment?.score ?? "—"}/5
                      </small>
                      <p><b>Suggested improvement:</b> {item.suggested_improvement}</p>
                    </article>
                  ))}
                </div>
              )}
              {Object.keys(report.skill_scores || {}).length > 0 && (
                <div className="admin-skill-score-list">
                  <h4>Skill-wise scores</h4>
                  {Object.entries(report.skill_scores).map(([skill, score]) => (
                    <div key={skill}><span>{skill}</span><strong>{score}/10</strong></div>
                  ))}
                </div>
              )}
              <div className="admin-report-columns">
                <div>
                  <h4>Strengths</h4>
                  <ul>{report.strengths?.map((item) => <li key={item}>{item}</li>)}</ul>
                </div>
                <div>
                  <h4>Areas to improve or validate</h4>
                  <ul>{report.improvement_areas?.map((item) => <li key={item}>{item}</li>)}</ul>
                </div>
              </div>
              <ResultSharingPanel interview={interview} />
            </>
          ) : (
            <p className="admin-report-placeholder">
              Run the AI evaluator to score correctness, technical knowledge, reasoning,
              communication, and skill matching using evidence from the transcript.
            </p>
          )}
        </section>
      )}

      {interview.resume && (
        <details className="admin-resume-review">
          <summary><FileText size={16} /> Resume used for this interview: {interview.resume.file_name}</summary>
          <pre>{interview.resume.extracted_text || "No extracted resume text is available."}</pre>
        </details>
      )}

      <section className="admin-transcript-section">
        <div className="admin-section-heading">
          <div>
            <p>INTERVIEW RECORD</p>
            <h3>Transcript & answer review</h3>
          </div>
          <span>{interview.responses.length} responses</span>
        </div>
        <div className="admin-transcript-list">
          {interview.responses.map((item) => (
            <article
              className="admin-transcript-item"
              key={`${item.question_index}-${item.question_text}`}
            >
              <div className="admin-transcript-question">
                <span>Q{item.question_index}</span>
                <strong>{item.question_text}</strong>
              </div>
              <p>{item.response_text || "No transcript captured."}</p>
              {item.evaluation && (
                <div className="admin-answer-evaluation">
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
            <div className="admin-dashboard-state">No submitted answers are available.</div>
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
      setMessage(error?.response?.data?.detail || "Unable to load result-sharing status.");
    }
  }, [interview.id]);

  useEffect(() => { void refresh(); }, [refresh]);

  const run = async (action) => {
    setBusy(true); setMessage("");
    try {
      await action();
      await refresh();
    } catch (error) {
      setMessage(error?.response?.data?.detail || "Unable to complete this result-sharing action.");
    } finally { setBusy(false); }
  };

  const delivery = state?.email_delivery;
  return <section className="admin-transcript-section">
    <div className="admin-section-heading"><div><p>STAGE 11</p><h3>Candidate result sharing</h3></div></div>
    <p className="admin-report-placeholder">Recipient: {state?.recipient_email || interview.candidate.email} {state && !state.recipient_verified && "(email is not verified)"}</p>
    <p className="admin-report-placeholder">Report: {state?.report ? `Approved (version ${state.report.version})` : "Awaiting admin approval"} · Email: {formatLabel(delivery?.status || "NOT_SENT")}</p>
    {delivery?.sent_at && <p className="admin-report-placeholder">Sent: {formatDate(delivery.sent_at)}</p>}
    {delivery?.error_detail && <p className="admin-warning">Email error: {delivery.error_detail}</p>}
    {state?.preview && <details className="admin-resume-review"><summary>Preview candidate-facing report</summary><p>{state.preview.evaluation_summary}</p><p><b>Overall score:</b> {state.preview.overall_score}/100</p></details>}
    <div className="admin-result-actions">
      <button type="button" className="admin-evaluate-button" disabled={busy || !state?.evaluation_complete} onClick={() => run(() => approveCandidateReport(interview.id))}>{state?.report ? "Report approved" : "Approve report for release"}</button>
      <button type="button" className="admin-evaluate-button" disabled={busy || !state?.report} onClick={() => run(async () => setEmailPreview(await previewResultEmail(interview.id)))}>Preview email</button>
      <button type="button" className="admin-evaluate-button" disabled={busy || !state?.report || !state?.recipient_verified || delivery?.status === "SENT"} onClick={() => run(() => sendCandidateResults(interview.id))}>Send results</button>
      <button type="button" className="admin-evaluate-button" disabled={busy || !state?.report || !state?.recipient_verified} onClick={() => run(() => sendCandidateResults(interview.id, true))}>Resend</button>
    </div>
    {emailPreview && <details open className="admin-resume-review"><summary>Email preview · {emailPreview.subject}</summary><p>To: {emailPreview.recipient_email}</p><pre>{emailPreview.text}</pre></details>}
    {message && <p className="admin-warning">{message}</p>}
  </section>;
};

const CandidateReview = ({
  candidate,
  selectedResume,
  actionLoading,
  onToggleStatus,
  onOpenResume,
  onOpenInterview,
}) => (
  <div className="admin-review-content">
    <div className="admin-detail-heading">
      <div>
        <p>CANDIDATE PROFILE</p>
        <h2>{candidate.full_name}</h2>
        <span className="admin-candidate-email">{candidate.email}</span>
      </div>
      <span className={candidate.is_active ? "admin-status-active" : "admin-status-inactive"}>
        {candidate.is_active ? "Active" : "Inactive"}
      </span>
    </div>
    <button
      type="button"
      className="admin-detail-back"
      onClick={onToggleStatus}
      disabled={actionLoading}
    >
      {candidate.is_active ? "Deactivate candidate" : "Reactivate candidate"}
    </button>
    <dl className="admin-candidate-facts">
      <div><dt>Phone</dt><dd>{candidate.phone_number}</dd></div>
      <div><dt>Location</dt><dd>{candidate.district}</dd></div>
      <div><dt>Skill category</dt><dd>{candidate.skill_category}</dd></div>
      <div><dt>Preferred language</dt><dd>{candidate.preferred_language}</dd></div>
      <div><dt>Registered</dt><dd>{formatDate(candidate.created_at)}</dd></div>
    </dl>

    <section className="admin-transcript-section">
      <div className="admin-section-heading">
        <div><p>DOCUMENTS</p><h3>Resumes</h3></div>
        <span>{candidate.resumes.length}</span>
      </div>
      {candidate.resumes.length ? (
        <div className="admin-resume-list">
          {candidate.resumes.map((resume) => (
            <button type="button" key={resume.id} onClick={() => onOpenResume(resume.id)}>
              <FileText size={17} />
              <span>{resume.file_name}<small>{formatDate(resume.created_at)}</small></span>
            </button>
          ))}
        </div>
      ) : <p className="admin-report-placeholder">No resumes uploaded.</p>}
      {selectedResume && (
        <details open className="admin-resume-review">
          <summary>{selectedResume.file_name} · Extracted text</summary>
          <pre>{selectedResume.extracted_text || "No extracted text is available."}</pre>
        </details>
      )}
    </section>

    <section className="admin-transcript-section">
      <div className="admin-section-heading">
        <div><p>HISTORY</p><h3>Interview history</h3></div>
        <span>{candidate.interviews.length}</span>
      </div>
      {candidate.interviews.map((interview) => (
        <button
          type="button"
          className="admin-history-row"
          key={interview.id}
          onClick={() => onOpenInterview(interview.id)}
        >
          <span><strong>{interview.role}</strong><small>{formatDate(interview.completed_at || interview.started_at)}</small></span>
          <span>{interview.evaluation_report?.overall_score != null
            ? `${interview.evaluation_report.overall_score}/10`
            : interview.status.replaceAll("_", " ")}</span>
        </button>
      ))}
      {!candidate.interviews.length && (
        <p className="admin-report-placeholder">No interviews in this candidate’s history.</p>
      )}
    </section>
  </div>
);

export default AdminDashboard;
