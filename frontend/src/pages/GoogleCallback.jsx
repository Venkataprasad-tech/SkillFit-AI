
import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import { useAuth } from "../context/AuthContext";
import "../styles/GoogleCallback.css";

const GoogleCallback = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  const processedRef = useRef(false);

  useEffect(() => {
    if (processedRef.current) return;

    processedRef.current = true;

    const processGoogleCallback = async () => {
      const searchParams = new URLSearchParams(
        window.location.search
      );

      const rawHash = window.location.hash.startsWith("#")
        ? window.location.hash.substring(1)
        : window.location.hash;

      const hashParams = new URLSearchParams(rawHash);

      const error = searchParams.get("error");

      // -----------------------------------------
      // GOOGLE AUTH ERROR
      // -----------------------------------------
      if (error) {
        window.history.replaceState(
          {},
          document.title,
          window.location.pathname
        );

        switch (error) {
          case "google_auth_cancelled":
            toast.error("Google sign-in was cancelled.");
            break;

          case "google_auth_failed":
            toast.error(
              "Google authentication failed. Please try again."
            );
            break;

          case "google_email_not_verified":
            toast.error(
              "Your Google email is not verified."
            );
            break;

          case "google_profile_incomplete":
            toast.error(
              "Unable to retrieve your Google profile."
            );
            break;

          case "account_inactive":
            toast.error(
              "Your SkillFit account is inactive."
            );
            break;

          default:
            toast.error(
              "Google sign-in failed. Please try again."
            );
        }

        navigate("/login", { replace: true });
        return;
      }

      // -----------------------------------------
      // GET TOKENS
      // -----------------------------------------
      const accessToken = hashParams.get("access_token");
      const refreshToken = hashParams.get("refresh_token");
      const tokenType =
        hashParams.get("token_type") || "bearer";

      console.log("Google OAuth callback started.");

      console.log(
        "Access token received:",
        Boolean(accessToken)
      );

      console.log(
        "Refresh token received:",
        Boolean(refreshToken)
      );

      // -----------------------------------------
      // TOKEN VALIDATION
      // -----------------------------------------
      if (!accessToken || !refreshToken) {
        console.error(
          "Google OAuth tokens are missing."
        );

        window.history.replaceState(
          {},
          document.title,
          window.location.pathname
        );

        toast.error(
          "Google sign-in could not be completed."
        );

        navigate("/login", { replace: true });
        return;
      }

      // -----------------------------------------
      // SAVE AUTHENTICATION AND LOAD PROFILE
      // -----------------------------------------
      try {
        await login(
          {
            access_token: accessToken,
            refresh_token: refreshToken,
            token_type: tokenType,
          },
          "candidate"
        );

        console.log(
          "Google authentication and profile loaded successfully."
        );

        // Store toast message for InterviewPage.
        sessionStorage.setItem(
          "google_login_success",
          "Google sign-in successful!"
        );

        // Remove tokens from the browser URL.
        window.history.replaceState(
          {},
          document.title,
          window.location.pathname
        );

        // Navigate only after login and profile loading finish.
        navigate("/interview", {
          replace: true,
        });
      } catch (error) {
        console.error(
          "Google authentication or profile loading failed:",
          error
        );

        // Remove OAuth tokens from the URL.
        window.history.replaceState(
          {},
          document.title,
          window.location.pathname
        );

        toast.error(
          "Google sign-in could not be completed. Please try again."
        );

        navigate("/login", {
          replace: true,
        });
      }
    };

    processGoogleCallback();
  }, [login, navigate]);

  return (
    <main className="google-callback-page">
      <div
        className="google-callback-orb"
        aria-hidden="true"
      />

      <div className="google-callback-card">
        <div
          className="google-callback-spinner"
          aria-hidden="true"
        />

        <h1>Signing you in</h1>

        <p>
          Connecting your Google account and
          preparing your interview.
        </p>
      </div>
    </main>
  );
};

export default GoogleCallback;
