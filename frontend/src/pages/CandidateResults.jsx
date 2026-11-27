import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getMyResult, getMyResults } from "../services/candidateService";
import "../styles/candidate-results.css";

const label = (value) => String(value || "").replaceAll("_", " ").replace(/\b\w/g, (item) => item.toUpperCase());
const date = (value) => value ? new Intl.DateTimeFormat("en-IN", { dateStyle: "medium" }).format(new Date(value)) : "Not available";

const CandidateResults = () => {
  const { interviewId } = useParams();
  const [items, setItems] = useState([]);
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true); setError("");
    try {
      if (interviewId) setReport(await getMyResult(interviewId));
      else setItems(await getMyResults());
    } catch (requestError) {
      setError(requestError?.response?.data?.detail || "Unable to load your interview results.");
    } finally { setLoading(false); }
  }, [interviewId]);
  useEffect(() => { void load(); }, [load]);

  if (loading) return <main className="candidate-results"><p>Loading your results…</p></main>;
  if (error) return <main className="candidate-results"><Link to="/candidate/profile">Back to profile</Link><p className="candidate-results__error">{error}</p></main>;
  if (!interviewId) return <main className="candidate-results"><Link to="/candidate/profile">← My profile</Link><h1>Interview results</h1><p>Approved performance reports from your interview history.</p><div className="candidate-results__list">{items.length ? items.map((item) => <Link key={item.interview_id} className="candidate-results__card" to={`/candidate/results/${item.interview_id}`}><strong>{item.role}</strong><span>{date(item.interview_date)} · {label(item.interview_status)}</span><span>{item.overall_score != null ? `${item.overall_score}/100` : "Score unavailable"}</span></Link>) : <p>No results have been released yet.</p>}</div></main>;
  const data = report?.report;
  return <main className="candidate-results"><Link to="/candidate/results">← All interview results</Link><header><p>SKILLFIT AI · PERFORMANCE REPORT</p><h1>{data?.job_role}</h1><span>{data?.candidate_name} · {date(data?.interview_date)}</span></header><section className="candidate-results__score"><span>Overall performance</span><strong>{data?.overall_score ?? "—"}<small>/100</small></strong><p>Evaluation status: {label(data?.evaluation_completion_status)}</p></section><section><h2>Skill assessment</h2><div className="candidate-results__skills">{Object.entries(data?.skill_assessment || {}).map(([name, score]) => <div key={name}><span>{label(name)}</span><strong>{score}/5</strong></div>)}</div></section><section className="candidate-results__columns"><div><h2>Strengths</h2><ul>{(data?.strengths || []).map((item) => <li key={item}>{item}</li>)}</ul></div><div><h2>Areas to improve</h2><ul>{(data?.improvement_areas || []).map((item) => <li key={item}>{item}</li>)}</ul></div></section><section><h2>Assessment summary</h2><p>{data?.evaluation_summary}</p></section></main>;
};

export default CandidateResults;
