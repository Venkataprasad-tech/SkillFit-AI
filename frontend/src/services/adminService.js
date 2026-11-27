import api from "./api";

export const getCompletedInterviews = async () => {
  const response = await api.get("/admin/interviews");
  return response.data;
};

export const getCompletedInterview = async (interviewId) => {
  const response = await api.get(
    `/admin/interviews/${encodeURIComponent(interviewId)}`
  );
  return response.data;
};

export const getCandidates = async () => {
  const response = await api.get("/admin/candidates");
  return response.data;
};

export const getCandidate = async (candidateId) => {
  const response = await api.get(
    `/admin/candidates/${encodeURIComponent(candidateId)}`
  );
  return response.data;
};

export const updateCandidateStatus = async (candidateId, isActive) => {
  const response = await api.patch(
    `/admin/candidates/${encodeURIComponent(candidateId)}/status`,
    { is_active: isActive }
  );
  return response.data;
};

export const getAdminResume = async (resumeId) => {
  const response = await api.get(
    `/admin/resumes/${encodeURIComponent(resumeId)}`
  );
  return response.data;
};

export const evaluateInterview = async (interviewId) => {
  const response = await api.post(
    `/admin/interviews/${encodeURIComponent(interviewId)}/evaluate`,
    null,
    { params: { reevaluate: true } }
  );
  return response.data;
};

export const retryFailedEvaluations = async (interviewId) => {
  const response = await api.post(
    `/admin/interviews/${encodeURIComponent(interviewId)}/evaluation/retry-failed`
  );
  return response.data;
};

export const saveInterviewDecision = async (interviewId, decision) => {
  const response = await api.put(
    `/admin/interviews/${encodeURIComponent(interviewId)}/decision`,
    decision
  );
  return response.data;
};

export const getResultDeliveryState = async (interviewId) => {
  const response = await api.get(`/admin/interviews/${encodeURIComponent(interviewId)}/result`);
  return response.data;
};

export const approveCandidateReport = async (interviewId, replaceExisting = false) => {
  const response = await api.post(
    `/admin/interviews/${encodeURIComponent(interviewId)}/result/approve`,
    { replace_existing: replaceExisting }
  );
  return response.data;
};

export const previewResultEmail = async (interviewId) => {
  const response = await api.get(`/admin/interviews/${encodeURIComponent(interviewId)}/result/email-preview`);
  return response.data;
};

export const sendCandidateResults = async (interviewId, resend = false) => {
  const action = resend ? "resend" : "send";
  const response = await api.post(`/admin/interviews/${encodeURIComponent(interviewId)}/result/${action}`);
  return response.data;
};
