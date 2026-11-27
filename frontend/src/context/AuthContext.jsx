
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { getMyProfile } from "../services/candidateService";

const AuthContext = createContext(null);

// ==========================================================
// SAFE JWT PAYLOAD DECODER
// ==========================================================
// Used only to read display information from a JWT.
// This does NOT validate the token.
// The backend remains responsible for authentication.
// ==========================================================

const decodeJwtPayload = (token) => {
  try {
    if (!token) {
      return null;
    }

    const parts = token.split(".");

    if (parts.length !== 3) {
      return null;
    }

    const base64Url = parts[1];

    const base64 = base64Url
      .replace(/-/g, "+")
      .replace(/_/g, "/");

    const padded = base64.padEnd(
      Math.ceil(base64.length / 4) * 4,
      "="
    );

    const jsonPayload = decodeURIComponent(
      atob(padded)
        .split("")
        .map(
          (character) =>
            `%${(
              "00" +
              character.charCodeAt(0).toString(16)
            ).slice(-2)}`
        )
        .join("")
    );

    return JSON.parse(jsonPayload);
  } catch (error) {
    console.error("Failed to decode JWT payload:", error);
    return null;
  }
};

// ==========================================================
// CREATE INITIAL USER OBJECT FROM JWT
// ==========================================================
// The JWT supplies an initial identity only.
// The actual profile is loaded from the database.
// ==========================================================

const createUserFromToken = (token, type) => {
  const payload = decodeJwtPayload(token);

  if (!payload) {
    return {
      id: null,
      email: null,
      full_name: null,
      user_type: type,
    };
  }

  return {
    id: payload.sub || null,
    email: payload.email || null,
    full_name: payload.full_name || payload.name || null,
    user_type: payload.user_type || type,
  };
};

// ==========================================================
// AUTH PROVIDER
// ==========================================================

export const AuthProvider = ({ children }) => {
  // --------------------------------------------------------
  // AUTHENTICATION STATE
  // --------------------------------------------------------

  const [accessToken, setAccessToken] = useState(
    () => localStorage.getItem("access_token")
  );

  const [refreshToken, setRefreshToken] = useState(
    () => localStorage.getItem("refresh_token")
  );

  const [userType, setUserType] = useState(
    () => localStorage.getItem("user_type")
  );

  const [tokenType, setTokenType] = useState(
    () => localStorage.getItem("token_type") || "bearer"
  );

  const [user, setUser] = useState(() => {
    const token = localStorage.getItem("access_token");
    const type = localStorage.getItem("user_type");

    if (!token) {
      return null;
    }

    // Temporary identity until the backend profile loads.
    return createUserFromToken(token, type || "candidate");
  });

  const [authReady, setAuthReady] = useState(
    () => !localStorage.getItem("access_token")
  );

  // --------------------------------------------------------
  // LOAD AUTHENTICATED USER PROFILE FROM DATABASE
  // --------------------------------------------------------

  const loadUserProfile = useCallback(async () => {
    const token = localStorage.getItem("access_token");
    const storedUserType =
      localStorage.getItem("user_type");

    if (storedUserType === "admin") {
      setAccessToken(token);
      setUserType("admin");
      setAuthReady(true);
      setUser((current) => ({
        ...(current || {}),
        user_type: "admin",
      }));
      return {
        id: null,
        user_type: "admin",
      };
    }

    if (!token) {
      setUser(null);
      setAccessToken(null);
      setRefreshToken(null);
      setUserType(null);
      setTokenType("bearer");
      setAuthReady(true);

      return null;
    }

    try {
      // GET /api/v1/candidates/me
      const profile = await getMyProfile();

      // Database values are the source of truth.
      setUser({
        ...profile,
        id: profile.id || null,
        email: profile.email || null,
        full_name: profile.full_name || null,
        user_type:
          profile.user_type ||
          localStorage.getItem("user_type") ||
          "candidate",
      });

      setAccessToken(token);
      setRefreshToken(localStorage.getItem("refresh_token"));
      setUserType(localStorage.getItem("user_type"));
      setTokenType(
        localStorage.getItem("token_type") || "bearer"
      );

      // Cache display information only.
      // Do not use this cache instead of the API response.
      localStorage.setItem("full_name", profile.full_name || "");
      localStorage.setItem("email", profile.email || "");

      return profile;
    } catch (error) {
      console.error("Unable to load user profile:", error);

      if (error.response?.status === 401) {
        // The backend rejected the access token.
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        localStorage.removeItem("user_type");
        localStorage.removeItem("token_type");
        localStorage.removeItem("full_name");
        localStorage.removeItem("email");

        setAccessToken(null);
        setRefreshToken(null);
        setUserType(null);
        setTokenType("bearer");
        setUser(null);
      }

      // For network errors or server errors, do not automatically
      // destroy the stored session.
      throw error;
    } finally {
      setAuthReady(true);
    }
  }, []);

  // --------------------------------------------------------
  // RESTORE SESSION AND FETCH PROFILE ON APP START
  // --------------------------------------------------------

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      setAuthReady(true);
      return;
    }

    loadUserProfile().catch(() => {
      // The error is logged inside loadUserProfile.
      // A later retry can reload the profile.
    });
  }, [loadUserProfile]);

  // --------------------------------------------------------
  // LOGIN
  // --------------------------------------------------------

  const login = useCallback(
    async (tokens, type = "candidate") => {
      if (!tokens?.access_token) {
        throw new Error("Access token is missing.");
      }

      if (!tokens.refresh_token) {
        throw new Error("Refresh token is missing.");
      }

      const newAccessToken = tokens.access_token;
      const newRefreshToken = tokens.refresh_token;
      const newTokenType = tokens.token_type || "bearer";

      // Save authentication data before requesting the profile.
      localStorage.setItem("access_token", newAccessToken);
      localStorage.setItem("refresh_token", newRefreshToken);
      localStorage.setItem("user_type", type);
      localStorage.setItem("token_type", newTokenType);

      setAccessToken(newAccessToken);
      setRefreshToken(newRefreshToken);
      setUserType(type);
      setTokenType(newTokenType);
      setAuthReady(false);

      // Show temporary identity while the profile request runs.
      setUser(createUserFromToken(newAccessToken, type));

      // Fetch actual name and email from the database.
      // If this fails, the caller can handle the login error.
      return await loadUserProfile();
    },
    [loadUserProfile]
  );

  // --------------------------------------------------------
  // LOGOUT
  // --------------------------------------------------------

  const logout = useCallback(() => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user_type");
    localStorage.removeItem("token_type");
    localStorage.removeItem("full_name");
    localStorage.removeItem("email");

    setAccessToken(null);
    setRefreshToken(null);
    setUserType(null);
    setTokenType("bearer");
    setUser(null);
    setAuthReady(true);
  }, []);

  // --------------------------------------------------------
  // AUTHENTICATION STATE
  // --------------------------------------------------------

  const isAuthenticated = Boolean(accessToken);

  // --------------------------------------------------------
  // CONTEXT VALUE
  // --------------------------------------------------------

  const contextValue = useMemo(
    () => ({
      accessToken,
      refreshToken,
      userType,
      tokenType,
      user,
      authReady,
      isAuthenticated,
      login,
      logout,
      loadUserProfile,
    }),
    [
      accessToken,
      refreshToken,
      userType,
      tokenType,
      user,
      authReady,
      isAuthenticated,
      login,
      logout,
      loadUserProfile,
    ]
  );

  // --------------------------------------------------------
  // PROVIDER
  // --------------------------------------------------------

  return (
    <AuthContext.Provider value={contextValue}>
      {children}
    </AuthContext.Provider>
  );
};

// ==========================================================
// USE AUTH
// ==========================================================

export const useAuth = () => {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      "useAuth must be used inside AuthProvider."
    );
  }

  return context;
};
