
import api from "./api";

// ==================================================
// UPLOAD RESUME
// ==================================================

export const uploadResume = async (file, onProgress) => {
  if (!(file instanceof File)) {
    throw new Error("Please select a valid resume file.");
  }

  const formData = new FormData();
  formData.append("file", file, file.name);

  const response = await api.post("/resumes/upload", formData, {
    headers: {
      "Content-Type": undefined,
    },
    transformRequest: [
      (data) => data,
    ],
    onUploadProgress: (event) => {
      if (event.total && typeof onProgress === "function") {
        onProgress(
          Math.round((event.loaded / event.total) * 100)
        );
      }
    },
  });

  return response.data;
};


// ==================================================
// GET CANDIDATE RESUMES
// ==================================================

export const getMyResumes = async () => {
  const response = await api.get("/resumes/me");

  return Array.isArray(response.data)
    ? response.data
    : [];
};


// ==================================================
// GET RESUME PREVIEW TEXT
// ==================================================

export const getResumePreview = async (resumeId) => {
  if (!resumeId) {
    throw new Error("Resume ID is required.");
  }

  const response = await api.get(
    `/resumes/${encodeURIComponent(resumeId)}/preview`
  );

  return response.data;
};


// ==================================================
// GET ORIGINAL RESUME FILE
// ==================================================

export const getResumeFile = async (resumeId) => {
  if (!resumeId) {
    throw new Error("Resume ID is required.");
  }

  const response = await api.get(
    `/resumes/${encodeURIComponent(resumeId)}/file`,
    {
      responseType: "blob",
    }
  );

  return response.data;
};
