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

export const adminSignupAvailability = async () => {
  const response = await api.get("/auth/admin/signup-availability");
  return response.data.available;
};

export const adminSignupStatus = async () => {
  const response = await api.get("/auth/admin/signup-availability");
  return response.data; // { available, requires_key }
};

export const adminSignup = async (data) => {
  const response = await api.post("/auth/admin/signup", data);
  return response.data;
};