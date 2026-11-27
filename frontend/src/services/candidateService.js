import api from "./api";

export const getMyProfile = async () => {
  const response = await api.get("/candidates/me");
  return response.data;
};

export const updateMyProfile = async (profile) => {
  const response = await api.patch("/candidates/me", profile);
  return response.data;
};

export const getMyResults = async () => {
  const response = await api.get("/candidates/results");
  return response.data;
};

export const getMyResult = async (interviewId) => {
  const response = await api.get(`/candidates/results/${encodeURIComponent(interviewId)}`);
  return response.data;
};
