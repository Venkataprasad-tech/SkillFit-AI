import {
  ArrowLeft,
  Bot,
  Camera,
  CheckCircle2,
  Ear,
  Globe2,
  Mic,
  ShieldCheck,
  Sparkles,
  User,
  Volume2,
} from "lucide-react";

import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { toast } from "react-toastify";

import StartInterviewDialog from "../components/candidate/StartInterviewDialog";
import UserMenu from "../components/common/UserMenu";
import { useAuth } from "../context/AuthContext";
import useFaceCount from "../hooks/useFaceCount";
import {
  createInterview,
  getInterviews,
} from "../services/interviewService";

import "../styles/LandingAdminCard.css";
import "../styles/InterviewPage.css";
import "../styles/InterviewDialog.css";
import "../styles/global.css";

const LANGUAGES = [
  { code: "en", name: "English", native: "English", badge: "GB" },
  { code: "kn", name: "Kannada", native: "ಕನ್ನಡ", badge: "IN" },
  { code: "hi", name: "Hindi", native: "हिन्दी", badge: "IN" },
];

const getLanguageCode = (language) => {
  const normalized = language?.toLowerCase();
  return LANGUAGES.find(
    ({ code, name }) =>
      code === normalized || name.toLowerCase() === normalized
  )?.code || "en";
};

/* Heights (0-1) for the sound bars between the speaker and the AI.
   Uneven on purpose so the wave looks like real speech. */
const WAVE_HEIGHTS = [
  0.35, 0.6, 0.9, 0.5, 0.75, 1, 0.55, 0.8, 0.4, 0.95, 0.6, 0.45, 0.7, 0.3,
];

/* User speaking (left)  ~~~ sound waves ~~~>  AI listening with its ears (right) */
const ConversationVisual = () => (
  <div
    className="convo"
    role="img"
    aria-label="You speak and SkillFit AI listens"
  >
    {/* LEFT: candidate speaking */}
    <div className="convo__party convo__party--user">
      <div className="convo__avatar convo__avatar--user">
        <User size={30} />
        <span className="convo__chip">
          <Mic size={13} />
        </span>
      </div>
      <div className="convo__label">
        <strong>You</strong>
        <span>Speaking</span>
      </div>
    </div>

    {/* MIDDLE: waves travelling from the user to the AI */}
    <div className="convo__waves" aria-hidden="true">
      {WAVE_HEIGHTS.map((height, index) => (
        <span key={index} style={{ "--i": index, "--h": height }} />
      ))}
    </div>

    {/* RIGHT: AI bot listening, ears on both sides */}
    <div className="convo__party convo__party--ai">
      <div className="convo__avatar convo__avatar--ai">
        <span className="convo__ear convo__ear--l">
          <Ear size={15} />
        </span>
        <Bot size={34} />
        <span className="convo__ear convo__ear--r">
          <Ear size={15} />
        </span>
      </div>
      <div className="convo__label">
        <strong>SkillFit AI</strong>
        <span>Listening</span>
      </div>
    </div>
  </div>
);

const InterviewPage = () => {
  const { user, userType } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const supportsMicMeter =
    typeof window !== "undefined" &&
    Boolean(window.AudioContext || window.webkitAudioContext);

  const videoRef = useRef(null);
  const [resumeDialogOpen, setResumeDialogOpen] = useState(false);
  const [selectedResume, setSelectedResume] = useState(null);
  const [mediaStream, setMediaStream] = useState(null);
  const [preparationStep, setPreparationStep] = useState("language");
  const [faceDetectionRetry, setFaceDetectionRetry] = useState(0);
  const [language, setLanguage] = useState(
    getLanguageCode(user?.preferred_language)
  );
  const [micLevel, setMicLevel] = useState(0);
  const [deviceError, setDeviceError] = useState("");
  const [deviceReady, setDeviceReady] = useState(false);
  const [isCheckingDevices, setIsCheckingDevices] = useState(false);
  const [isStarting, setIsStarting] = useState(false);
  const { faceCount, isLoading: isFaceDetectionLoading, error: faceDetectionError } =
    useFaceCount(videoRef, deviceReady, faceDetectionRetry);

  useEffect(() => {
    const googleLoginSuccess = sessionStorage.getItem(
      "google_login_success"
    );

    if (googleLoginSuccess) {
      toast.success(googleLoginSuccess);

      sessionStorage.removeItem("google_login_success");
    }
  }, []);

  useEffect(() => {
    if (videoRef.current && mediaStream) {
      videoRef.current.srcObject = mediaStream;
    }

    return () => {
      mediaStream?.getTracks().forEach((track) => track.stop());
    };
  }, [mediaStream]);

  useEffect(() => {
    if (!mediaStream) {
      return undefined;
    }

    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return undefined;

    const context = new AudioContextClass();
    const source = context.createMediaStreamSource(mediaStream);
    const analyser = context.createAnalyser();
    let frameId;
    let lastUpdate = 0;

    analyser.fftSize = 512;
    const samples = new Uint8Array(analyser.fftSize);
    source.connect(analyser);
    context.resume().catch((error) => {
      setDeviceError(error.message || "Unable to test the microphone.");
    });

    const updateLevel = (timestamp) => {
      analyser.getByteTimeDomainData(samples);

      if (timestamp - lastUpdate > 120) {
        const sum = samples.reduce((total, sample) => {
          const normalized = (sample - 128) / 128;
          return total + normalized * normalized;
        }, 0);
        const rms = Math.sqrt(sum / samples.length);
        setMicLevel(Math.min(100, Math.round(rms * 350)));
        lastUpdate = timestamp;
      }

      frameId = requestAnimationFrame(updateLevel);
    };

    frameId = requestAnimationFrame(updateLevel);

    return () => {
      cancelAnimationFrame(frameId);
      source.disconnect();
      context.close().catch((error) => {
        console.error("Unable to close microphone test:", error);
      });
    };
  }, [mediaStream]);

  const handleResumeSelected = (resume) => {
    setSelectedResume(resume);
    setPreparationStep("language");
    setResumeDialogOpen(false);
    setDeviceError("");
    setDeviceReady(false);
    setMediaStream(null);
    setMicLevel(0);
  };

  const handleSpeakerTest = () => {
    if (!window.speechSynthesis) {
      setDeviceError("Speaker playback is not supported by this browser.");
      return;
    }

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(
      "Your audio is working. You are ready for your interview."
    );
    utterance.lang = language;
    utterance.onerror = (error) => {
      setDeviceError(error.error || "Unable to play the speaker test.");
    };
    window.speechSynthesis.speak(utterance);
  };

  const handleCheckDevices = async () => {
    setDeviceError("");

    if (!navigator.mediaDevices?.getUserMedia) {
      setDeviceError(
        "Camera and microphone access requires a supported browser and a secure connection (HTTPS or localhost)."
      );
      return;
    }

    setIsCheckingDevices(true);

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
        video: true,
      });

      const hasAudio = stream.getAudioTracks().some(
        (track) => track.readyState === "live"
      );
      const hasVideo = stream.getVideoTracks().some(
        (track) => track.readyState === "live"
      );

      if (!hasAudio || !hasVideo) {
        stream.getTracks().forEach((track) => track.stop());
        setDeviceReady(false);
        setDeviceError(
          "A working camera and microphone are both required. Check that they are connected and enabled."
        );
        return;
      }

      setMediaStream(stream);
      setDeviceReady(true);
    } catch (error) {
      setDeviceReady(false);
      setDeviceError(
        error?.name === "NotAllowedError" || error?.name === "SecurityError"
          ? "Camera or microphone permission was denied. Allow both in your browser's site settings, then try again."
          : error?.name === "NotFoundError"
            ? "No camera or microphone was found. Connect both devices and try again."
            : error?.message ||
              "Unable to access your camera and microphone. Check your browser permissions and try again."
      );
    } finally {
      setIsCheckingDevices(false);
    }
  };

  const handleStartInterview = async () => {
    if (isStarting) return;

    if (!selectedResume?.id) {
      toast.error("Choose a resume before continuing.");
      return;
    }

    if (!deviceReady) {
      toast.error("Allow camera and microphone access before continuing.");
      return;
    }

    if (faceCount !== 1) {
      toast.error(
        faceCount > 1
          ? "Only one person should be visible in the camera."
          : "Make sure your face is visible in the camera before continuing."
      );
      return;
    }

    setIsStarting(true);

    try {
      const interviews = await getInterviews();

      if (!Array.isArray(interviews)) {
        throw new Error("The server returned an unexpected interview list.");
      }

      const activeInterview = interviews.find(
        (interview) => interview.status === "in_progress"
      );

      if (activeInterview?.id) {
        const activeLanguage =
          activeInterview.configuration?.language || language;
        sessionStorage.setItem(
          "current_interview_id",
          activeInterview.id
        );
        sessionStorage.setItem(
          "current_interview_language",
          activeLanguage
        );
        toast.info("Resuming your active interview.");
        navigate("/interview/room", {
          state: { interviewId: activeInterview.id },
        });
        return;
      }

      const interview = await createInterview({
        title: "SkillFit AI Interview",
        role: user?.skill_category || "General",
        resume_id: selectedResume.id,
        total_questions: 5,
        configuration: { language },
      });

      if (!interview?.id) {
        throw new Error(
          "Interview was created, but the server did not return an interview ID."
        );
      }

      sessionStorage.setItem("current_interview_id", interview.id);
      sessionStorage.setItem("current_resume_id", selectedResume.id);
      sessionStorage.setItem("current_interview_language", language);
      sessionStorage.setItem(
        "current_resume_name",
        selectedResume.file_name || ""
      );
      navigate("/interview/room", {
        state: { interviewId: interview.id },
      });
    } catch (error) {
      const detail = error.response?.data?.detail;

      toast.error(
        typeof detail === "string"
          ? detail
          : error.message ||
            "Unable to create interview. Please try again."
      );

      console.error("Interview creation failed:", error);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <>
      {!selectedResume ? (
        <main className="interview-page">

          {/* ==============================================
          BACKGROUND
          ============================================== */}

          <div
            className="interview-bg interview-bg--blue"
            aria-hidden="true"
          />

          <div
            className="interview-bg interview-bg--purple"
            aria-hidden="true"
          />

          <div
            className="interview-grid"
            aria-hidden="true"
          />

          {/* ==============================================
          HEADER
          ============================================== */}

          <header className="interview-header">
            <div className="interview-brand">
              <div className="interview-brand__mark">
                <Sparkles size={20} />
              </div>

              <div>
                <div className="interview-brand__name">
                  Skill<span>Fit</span> AI
                </div>

                <div className="interview-brand__tagline">
                  AI-Powered Workforce Assessment
                </div>
              </div>
            </div>

            <div className="interview-header__right">
              <UserMenu />
            </div>
          </header>

          {/* ==============================================
          MAIN CONTENT
          ============================================== */}

          <section className="interview-shell">
            <div className="interview-card">

              {/* LEFT: message + action */}

              <div className="interview-card__main">

                {/* TOP BADGE */}

                <div className="interview-kicker">
                  <ShieldCheck size={16} />
                  SECURE AI INTERVIEW
                </div>

                {/* TITLE */}

                <h1 className="interview-title">
                  Your interview
                  <span> starts here.</span>
                </h1>

                <p className="interview-description">
                  SkillFit AI will conduct an adaptive,
                  conversational interview based on your
                  profile, skills and experience.
                </p>

                {/* START BUTTON */}

                <button
                  type="button"
                  className="interview-start-button"
                  onClick={() => setResumeDialogOpen(true)}
                >
                  <Mic size={19} />
                  Start Interview
                </button>

                {/* NOTE */}

                <p className="interview-note">
                  Make sure your microphone is connected
                  and you are in a quiet environment.
                </p>

                {/* USER TYPE */}

                {userType && (
                  <div className="interview-user-type">
                    Signed in as{" "}
                    <strong>{userType}</strong>
                  </div>
                )}

              </div>


              {/* RIGHT: you speak -> AI listens + interview information */}

              <aside
                className="interview-card__side"
                aria-label="What to expect"
              >

                <ConversationVisual />

                {/* INTERVIEW INFORMATION */}

                <div className="interview-info-grid">

                  <div className="interview-info-card">
                    <div className="interview-info-card__icon">
                      <Mic size={20} />
                    </div>

                    <div>
                      <strong>Voice Interview</strong>

                      <p>
                        Answer questions naturally using
                        your microphone.
                      </p>
                    </div>
                  </div>

                  <div className="interview-info-card">
                    <div className="interview-info-card__icon">
                      <Sparkles size={20} />
                    </div>

                    <div>
                      <strong>Adaptive AI</strong>

                      <p>
                        Questions adapt according to
                        your responses.
                      </p>
                    </div>
                  </div>

                  <div className="interview-info-card">
                    <div className="interview-info-card__icon">
                      <ShieldCheck size={20} />
                    </div>

                    <div>
                      <strong>Evidence Based</strong>

                      <p>
                        Responses are evaluated against
                        relevant skills.
                      </p>
                    </div>
                  </div>

                </div>

              </aside>

            </div>
          </section>

          {/* ==============================================
          FOOTER
          ============================================== */}

          <footer className="interview-footer">
            SkillFit AI
            <span>•</span>
            AI-Powered Workforce Assessment
            <span>•</span>
            2026
          </footer>

          <StartInterviewDialog
            open={resumeDialogOpen}
            onClose={() => setResumeDialogOpen(false)}
            onProceed={handleResumeSelected}
            preferredResumeId={location.state?.resumeId}
          />
        </main>
      ) : (
        <main className="interview-preparation-page">
          <div className="preparation-container prep-studio">

            {/* =============================================
                LEFT: context (title, progress, resume, privacy)
                ============================================= */}

            <aside className="prep-side">
              <header className="preparation-header">
                <div className="preparation-heading-icon">
                  {preparationStep === "language" ? (
                    <Globe2 size={24} />
                  ) : (
                    <ShieldCheck size={24} />
                  )}
                </div>
                <div>
                  <p className="preparation-eyebrow">INTERVIEW PREPARATION</p>
                  <h1>
                    {preparationStep === "language"
                      ? "Choose your language"
                      : "Check your devices"}
                  </h1>
                  <p>
                    {preparationStep === "language"
                      ? "Pick the language you are most comfortable speaking."
                      : "Allow camera and microphone access before joining the interview."}
                  </p>
                </div>
              </header>

              <ol
                className="preparation-steps preparation-steps--vertical"
                aria-label="Preparation progress"
              >
                <li
                  className={`preparation-steps__item ${
                    preparationStep === "language"
                      ? "is-active"
                      : "is-done"
                  }`}
                >
                  <span>1</span>
                  Language
                </li>

                <li
                  className="preparation-steps__line"
                  aria-hidden="true"
                />

                <li
                  className={`preparation-steps__item ${
                    preparationStep === "devices"
                      ? "is-active"
                      : ""
                  }`}
                >
                  <span>2</span>
                  Devices
                </li>
              </ol>

              <section className="selected-resume-card">
                <div className="selected-resume-icon">
                  <Sparkles size={22} />
                </div>
                <div className="selected-resume-details">
                  <span>Resume selected for this interview</span>
                  <strong>{selectedResume.file_name || "Your resume"}</strong>
                </div>
                <button
                  type="button"
                  className="preparation-back-button"
                  onClick={() => setResumeDialogOpen(true)}
                  disabled={isStarting || isCheckingDevices}
                >
                  Change
                </button>
              </section>

              <div className="preparation-notice">
                <ShieldCheck size={20} />
                <p>
                  Your browser controls camera and microphone permissions.
                  SkillFit AI cannot access either device until you allow it.
                </p>
              </div>
            </aside>


            {/* =============================================
                RIGHT: working stage
                ============================================= */}

            <section className="prep-stage">

              {preparationStep === "language" ? (
                <>
                  <div className="device-checks-heading">
                    <h2>Interview language</h2>
                    <span>{LANGUAGES.length} available</span>
                  </div>

                  <section
                    className="language-selection"
                    aria-label="Interview language"
                  >
                    {LANGUAGES.map((option) => (
                      <button
                        type="button"
                        key={option.code}
                        className={`language-option ${
                          language === option.code
                            ? "language-option--selected"
                            : ""
                        }`}
                        onClick={() => setLanguage(option.code)}
                        aria-pressed={language === option.code}
                      >
                        <span className="language-option__badge">
                          {option.badge}
                        </span>
                        <span className="language-option__text">
                          <strong>{option.name}</strong>
                          <small>{option.native}</small>
                        </span>
                        {language === option.code && (
                          <CheckCircle2 size={19} aria-hidden="true" />
                        )}
                      </button>
                    ))}
                  </section>

                  <div className="preparation-footer preparation-footer--end">
                    <button
                      type="button"
                      className="preparation-primary-button language-continue"
                      onClick={() => setPreparationStep("devices")}
                    >
                      Continue with{" "}
                      {LANGUAGES.find((item) => item.code === language)?.name}
                      <span aria-hidden="true">→</span>
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <div className="device-checks-heading">
                    <h2>Camera and microphone</h2>
                    <span>{deviceReady ? "Both ready" : "Permission required"}</span>
                  </div>

                  <div className="device-check-grid">
                    <section className="device-check-card device-check-card--camera">
                      <div className="device-check-title">
                        <div className="device-check-icon">
                          <Camera size={21} />
                        </div>
                        <div>
                          <h3>Camera</h3>
                          <p>Check your camera preview and framing.</p>
                        </div>
                      </div>
                      <div className="camera-stage">
                        <div className="camera-preview">
                          {mediaStream ? (
                            <video
                              ref={videoRef}
                              className="camera-preview-video"
                              autoPlay
                              muted
                              playsInline
                            />
                          ) : (
                            <div className="camera-preview-placeholder">
                              <Camera size={28} />
                              <span>Your camera preview appears here</span>
                            </div>
                          )}
                        </div>
                        <p className="device-test-status" role="status">
                          {isFaceDetectionLoading
                            ? "Loading local face check..."
                            : faceDetectionError
                              ? "Face check unavailable."
                              : faceCount === 1
                                ? "One person detected."
                                : faceCount > 1
                                  ? `${faceCount} people detected. Only one person may continue.`
                                  : faceCount === 0
                                    ? "No person detected. Center your face in the camera."
                                    : deviceReady
                                      ? "Waiting for camera image..."
                                      : "Not checked"}
                        </p>
                      </div>
                    </section>

                    <section className="device-check-card device-check-card--audio">
                      <div className="device-check-title">
                        <div className="device-check-icon">
                          <Mic size={21} />
                        </div>
                        <div>
                          <h3>Microphone</h3>
                          <p>Speak naturally; your browser will request access.</p>
                        </div>
                      </div>
                      <div className="device-status-area">
                        <Mic size={30} />
                        <span>
                          {deviceReady
                            ? supportsMicMeter
                              ? "Speak to test your microphone level."
                              : "Microphone access is active; this browser cannot display an input level."
                            : "Allow microphone access to verify your audio input."}
                        </span>
                        {supportsMicMeter && (
                          <div
                            className="microphone-level"
                            role="meter"
                            aria-label="Microphone input level"
                            aria-valuemin={0}
                            aria-valuemax={100}
                            aria-valuenow={micLevel}
                          >
                            <span style={{ width: `${micLevel}%` }} />
                          </div>
                        )}
                      </div>
                      <p className="device-test-status" role="status">
                        {deviceReady
                          ? "Microphone access is allowed by your browser."
                          : "Not checked"}
                      </p>
                      <button
                        type="button"
                        className="device-test-button"
                        onClick={handleSpeakerTest}
                        disabled={!deviceReady || isStarting}
                      >
                        <Volume2 size={17} />
                        Test speaker
                      </button>
                    </section>
                  </div>

                  {(deviceError || faceDetectionError) && (
                    <p className="device-error" role="alert">
                      {deviceError || faceDetectionError}
                    </p>
                  )}

                  {faceDetectionError && (
                    <button
                      type="button"
                      className="device-test-button"
                      onClick={() =>
                        setFaceDetectionRetry((retry) => retry + 1)
                      }
                      disabled={isFaceDetectionLoading || isStarting}
                    >
                      Retry face check
                    </button>
                  )}

                  {faceCount > 1 && (
                    <p className="face-count-warning" role="alert">
                      More than one person is visible. Please ensure you are alone
                      before starting.
                    </p>
                  )}

                  <div className="preparation-footer">
                    <button
                      type="button"
                      className="preparation-back-button"
                      onClick={() => {
                        setPreparationStep("language");
                      }}
                      disabled={isStarting || isCheckingDevices}
                    >
                      <ArrowLeft size={17} />
                      Back to language
                    </button>

                    <button
                      type="button"
                      className="preparation-primary-button"
                      onClick={
                        deviceReady
                          ? handleStartInterview
                          : handleCheckDevices
                      }
                      disabled={
                        isStarting ||
                        isCheckingDevices ||
                        (deviceReady &&
                          (faceCount !== 1 || Boolean(faceDetectionError)))
                      }
                    >
                      {isCheckingDevices
                        ? "Checking devices..."
                        : isStarting
                        ? "Preparing interview..."
                        : deviceReady
                          ? "Start Interview"
                          : "Allow camera and microphone"}
                    </button>
                  </div>
                  <p className="preparation-hint">
                    {isStarting
                      ? "Creating your interview session..."
                      : faceCount > 1
                        ? "Only one person may be visible during an interview."
                        : deviceReady && faceCount === 1
                          ? "Your camera and microphone are ready."
                        : "Your browser will ask you to allow camera and microphone access."}
                  </p>
                </>
              )}

            </section>
          </div>

          <StartInterviewDialog
            open={resumeDialogOpen}
            onClose={() => setResumeDialogOpen(false)}
            onProceed={handleResumeSelected}
            preferredResumeId={selectedResume.id}
          />
        </main>
      )}
    </>
  );
};

export default InterviewPage;