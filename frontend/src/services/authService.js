import api from "./api";


export const candidateSignup = async (data) => {
  const response = await api.post(
    "/auth/candidate/signup",
    data
  );

  return response.data;
};


export const candidateLogin = async (data) => {
  const response = await api.post(
    "/auth/candidate/login",
    data
  );

  return response.data;
};


export const adminLogin = async (data) => {
  const response = await api.post(
    "/auth/admin/login",
    data
  );

  return response.data;
};