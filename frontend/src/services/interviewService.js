
import api from "./api";

/**
 * Interview API service.
 * Uses the shared Axios instance for base URL and authentication.
 */

export const createInterview = async (interviewData = {}) => {
  const response = await api.post("/interviews", interviewData);
  return response.data;
};

export const getInterviews = async () => {
  const response = await api.get("/interviews");
  return response.data;
};

export const getInterviewById = async (interviewId) => {
  const response = await api.get(`/interviews/${interviewId}`);
  return response.data;
};

export const startInterview = async (interviewId) => {
  if (!interviewId) {
    throw new Error("Interview ID is required.");
  }

  const response = await api.post(
    `/interviews/${encodeURIComponent(interviewId)}/start`
  );
  return response.data;
};

export const transcribeAnswerSegment = async (
  interviewId,
  questionId,
  audioBlob,
  language
) => {
  const formData = new FormData();
  const extension = audioBlob.type.includes("ogg")
    ? "ogg"
    : audioBlob.type.includes("mp4")
      ? "mp4"
      : "webm";
  formData.append(
    "file",
    audioBlob,
    `answer-segment.${extension}`
  );
  formData.append("language", language);

  const response = await api.post(
    `/interviews/${encodeURIComponent(interviewId)}/questions/${encodeURIComponent(questionId)}/transcribe`,
    formData,
    {
      headers: { "Content-Type": undefined },
      transformRequest: [(data) => data],
    }
  );
  return response.data;
};

export const submitInterviewAnswer = async (
  interviewId,
  questionId,
  responseText
) => {
  const response = await api.post(
    `/interviews/${encodeURIComponent(interviewId)}/questions/${encodeURIComponent(questionId)}/answer`,
    { response_text: responseText }
  );
  return response.data;
};

export const listInterviews = async () => {
  const response = await api.get("/interviews");

  // Support the standard array response and a paginated response.
  const data = response.data;

  if (Array.isArray(data)) {
    return data;
  }

  if (Array.isArray(data?.items)) {
    return data.items;
  }

  return [];
};

export const completeInterview = async (interviewId) => {
  if (!interviewId) {
    throw new Error("Interview ID is required.");
  }

  const response = await api.post(
    `/interviews/${encodeURIComponent(interviewId)}/complete`
  );
  return response.data;
};