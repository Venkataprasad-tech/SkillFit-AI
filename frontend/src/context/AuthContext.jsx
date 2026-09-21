import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
} from "react";


const AuthContext = createContext(null);


// ==========================================================
// SAFE JWT PAYLOAD DECODER
// ==========================================================
//
// This is ONLY used to read display information from the JWT.
// It does NOT validate the JWT.
//
// Actual authentication/authorization must still happen
// through the backend.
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


    const jsonPayload =
      decodeURIComponent(
        atob(padded)
          .split("")
          .map(
            (character) =>
              `%${(
                "00" +
                character
                  .charCodeAt(0)
                  .toString(16)
              ).slice(-2)}`
          )
          .join("")
      );


    return JSON.parse(
      jsonPayload
    );

  } catch (error) {

    console.error(
      "Failed to decode JWT payload:",
      error
    );

    return null;
  }
};


// ==========================================================
// CREATE USER OBJECT FROM JWT
// ==========================================================

const createUserFromToken = (
  token,
  type
) => {

  const payload =
    decodeJwtPayload(token);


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

    full_name:
      payload.full_name ||
      payload.name ||
      null,

    user_type:
      payload.user_type ||
      type,
  };
};


// ==========================================================
// AUTH PROVIDER
// ==========================================================

export const AuthProvider = ({
  children,
}) => {

  // ========================================================
  // INITIAL STATE
  // ========================================================

  const [accessToken, setAccessToken] =
    useState(
      () =>
        localStorage.getItem(
          "access_token"
        )
    );


  const [refreshToken, setRefreshToken] =
    useState(
      () =>
        localStorage.getItem(
          "refresh_token"
        )
    );


  const [userType, setUserType] =
    useState(
      () =>
        localStorage.getItem(
          "user_type"
        )
    );


  const [tokenType, setTokenType] =
    useState(
      () =>
        localStorage.getItem(
          "token_type"
        ) || "bearer"
    );


  const [user, setUser] =
    useState(() => {

      const token =
        localStorage.getItem(
          "access_token"
        );

      const type =
        localStorage.getItem(
          "user_type"
        );


      if (!token) {
        return null;
      }


      return createUserFromToken(
        token,
        type || "candidate"
      );
    });


  // ========================================================
  // LOGIN
  // ========================================================

  const login = useCallback(
    (
      tokens,
      type = "candidate"
    ) => {

      // ----------------------------------------------------
      // Validate access token
      // ----------------------------------------------------

      if (
        !tokens ||
        !tokens.access_token
      ) {
        throw new Error(
          "Access token is missing."
        );
      }


      // ----------------------------------------------------
      // Validate refresh token
      // ----------------------------------------------------

      if (
        !tokens.refresh_token
      ) {
        throw new Error(
          "Refresh token is missing."
        );
      }


      const newAccessToken =
        tokens.access_token;


      const newRefreshToken =
        tokens.refresh_token;


      const newTokenType =
        tokens.token_type ||
        "bearer";


      // ----------------------------------------------------
      // Build user object
      // ----------------------------------------------------

      const newUser =
        createUserFromToken(
          newAccessToken,
          type
        );


      // ----------------------------------------------------
      // Save authentication data
      // ----------------------------------------------------

      localStorage.setItem(
        "access_token",
        newAccessToken
      );


      localStorage.setItem(
        "refresh_token",
        newRefreshToken
      );


      localStorage.setItem(
        "user_type",
        type
      );


      localStorage.setItem(
        "token_type",
        newTokenType
      );


      // ----------------------------------------------------
      // Update React state immediately
      // ----------------------------------------------------

      setAccessToken(
        newAccessToken
      );


      setRefreshToken(
        newRefreshToken
      );


      setUserType(
        type
      );


      setTokenType(
        newTokenType
      );


      setUser(
        newUser
      );

    },
    []
  );


  // ========================================================
  // LOGOUT
  // ========================================================

  const logout = useCallback(() => {

    // ----------------------------------------------------
    // Remove local storage values
    // ----------------------------------------------------

    localStorage.removeItem(
      "access_token"
    );

    localStorage.removeItem(
      "refresh_token"
    );

    localStorage.removeItem(
      "user_type"
    );

    localStorage.removeItem(
      "token_type"
    );


    // ----------------------------------------------------
    // Clear React state
    // ----------------------------------------------------

    setAccessToken(null);

    setRefreshToken(null);

    setUserType(null);

    setTokenType("bearer");

    setUser(null);

  }, []);


  // ========================================================
  // AUTHENTICATION STATE
  // ========================================================

  const isAuthenticated =
    Boolean(accessToken);


  // ========================================================
  // CONTEXT VALUE
  // ========================================================

  const contextValue = useMemo(
    () => ({
      accessToken,
      refreshToken,
      userType,
      tokenType,
      user,
      isAuthenticated,
      login,
      logout,
    }),
    [
      accessToken,
      refreshToken,
      userType,
      tokenType,
      user,
      isAuthenticated,
      login,
      logout,
    ]
  );


  // ========================================================
  // PROVIDER
  // ========================================================

  return (
    <AuthContext.Provider
      value={contextValue}
    >
      {children}
    </AuthContext.Provider>
  );
};


// ==========================================================
// USE AUTH
// ==========================================================

export const useAuth = () => {

  const context =
    useContext(AuthContext);


  if (!context) {
    throw new Error(
      "useAuth must be used inside AuthProvider."
    );
  }


  return context;
};