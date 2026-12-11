import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Bot,
  Briefcase,
  Camera,
  CameraOff,
  Check,
  CheckCircle2,
  Clock3,
  GraduationCap,
  LoaderCircle,
  Mic,
  MicOff,
  PhoneOff,
  Send,
  ShieldCheck,
  Sparkles,
  Volume2,
  VolumeX,
} from "lucide-react";
import { toast } from "react-toastify";

import UserMenu from "../components/common/UserMenu";
import useFaceCount from "../hooks/useFaceCount";
import {
  completeInterview,
  getInterviewById,
  startInterview,
  submitInterviewAnswer,
  transcribeAnswerSegment,
} from "../services/interviewService";
import "../styles/InterviewPage.css";
import "../styles/global.css";
import "../styles/InterviewRoomPage.css";

const TRANSCRIPTION_SEGMENT_MS = 5000;
// Interview length: 10 minutes. Keep in sync with INTERVIEW_DURATION_SECONDS in the backend.
const INTERVIEW_TARGET_SECONDS = 10 * 60;
const MIN_ANSWERS_TO_FINISH = 5;
// Timer is white until 5 minutes are left, then turns red.
const TIMER_WARNING_SECONDS = 5 * 60;
const SPEECH_LOCALES = { en: "en-IN", kn: "kn-IN", hi: "hi-IN" };
const RING_RADIUS = 52;
const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;

const getPreferredVoice = (voices, language) => {
  const priorities = {
    en: ["en-IN", "en-US", "en-GB", "en"],
    kn: ["kn-IN", "kn", "hi-IN", "hi", "en-IN", "en"],
    hi: ["hi-IN", "hi", "en-IN", "en"],
  };
  const languagePriorities = priorities[language] || priorities.en;

  for (const locale of languagePriorities) {
    const voice = voices.find(
      ({ lang }) =>
        lang?.toLowerCase() === locale.toLowerCase() ||
        (locale.length === 2 &&
          lang?.toLowerCase().startsWith(`${locale.toLowerCase()}-`))
    );
    if (voice) return voice;
  }

  return null;
};

const appendText = (current, next) =>
  [current.trim(), next.trim()].filter(Boolean).join(" ");

const formatTime = (seconds) => {
  const safeSeconds = Math.max(0, Math.floor(seconds));
  const minutes = Math.floor(safeSeconds / 60);
  const remainingSeconds = safeSeconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(
    remainingSeconds
  ).padStart(2, "0")}`;
};

/**
 * The API returns UTC datetimes, sometimes without a "Z" suffix.
 * `new Date("2026-12-09T10:00:00")` is parsed as LOCAL time, which shifted the
 * timer by the user's UTC offset (e.g. +5:30 in India -> 333:33 elapsed).
 * Treat timestamps without a timezone as UTC.
 */
const parseServerTime = (value) => {
  if (!value) return NaN;
  const text = String(value).trim();
  const hasTimezone = /(Z|[+-]\d{2}:?\d{2})$/i.test(text);
  return new Date(hasTimezone ? text : `${text}Z`).getTime();
};

const getErrorMessage = (error, fallback) => {
  const detail = error?.response?.data?.detail;
  return typeof detail === "string" ? detail : error?.message || fallback;
};

const describeCandidateLevel = (level) => {
  if (!level) return null;

  const years = Number(level.years_of_experience);
  const hasYears = Number.isFinite(years) && years > 0;
  const isExperienced = level.experience_level === "experienced";
  const yearsText = hasYears
    ? `${Number.isInteger(years) ? years : years.toFixed(1)} ${
        years === 1 ? "year" : "years"
      }`
    : null;

  return {
    isExperienced,
    title: isExperienced ? "Experienced" : "Fresher",
    detail: isExperienced
      ? yearsText
        ? `${yearsText} of experience`
        : "Professional experience"
      : "0 years · entry level",
    summary: level.summary || "",
    seniority: level.seniority || "",
  };
};

const InterviewRoomPage = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const interviewId =
    location.state?.interviewId ||
    sessionStorage.getItem("current_interview_id");
  const language =
    sessionStorage.getItem("current_interview_language") || "en";

  const videoRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const recorderRef = useRef(null);
  const startRecordingSegmentRef = useRef(null);
  const segmentTimerRef = useRef(null);
  const speechRequestRef = useRef(0);
  const speechVoicesTimeoutRef = useRef(null);
  const spokenQuestionRef = useRef(null);
  const recordingRef = useRef(false);
  const transcriptionQueueRef = useRef(Promise.resolve());
  const finishRequestRef = useRef(false);

  const [session, setSession] = useState(null);
  const [error, setError] = useState("");
  const [retryCount, setRetryCount] = useState(0);
  const [mediaStream, setMediaStream] = useState(null);
  const [cameraError, setCameraError] = useState("");
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [transcriptionError, setTranscriptionError] = useState("");
  const [transcript, setTranscript] = useState("");
  const [answer, setAnswer] = useState("");
  const [answerSubmitted, setAnswerSubmitted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isLoadingNext, setIsLoadingNext] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [speechStatus, setSpeechStatus] = useState("idle");
  const [speechError, setSpeechError] = useState("");
  const [answeredCount, setAnsweredCount] = useState(0);
  const [isCameraEnabled, setIsCameraEnabled] = useState(true);
  const [isMicEnabled, setIsMicEnabled] = useState(true);
  const [isSpeakerMuted, setIsSpeakerMuted] = useState(false);

  const isComplete = session?.status === "completed";
  const isCameraReady = Boolean(mediaStream && !isComplete);
  const sessionId = session?.interview_id;
  const sessionStatus = session?.status;
  const currentQuestionId = session?.current_question?.id;
  const currentQuestionText = session?.current_question?.question_text;
  const {
    faceCount,
    isLoading: isFaceDetectionLoading,
    error: faceDetectionError,
  } = useFaceCount(videoRef, isCameraReady);
  const isSingleCandidateVisible = faceCount === 1;
  const isQuestionAudioActive =
    speechStatus === "loading" || speechStatus === "speaking";
  const isAiSpeaking = speechStatus === "speaking";
  const hasFaceCountIssue =
    !isComplete &&
    !isFaceDetectionLoading &&
    !faceDetectionError &&
    faceCount !== null &&
    !isSingleCandidateVisible;

  useEffect(() => {
    if (!interviewId) {
      navigate("/interview", { replace: true });
      return undefined;
    }

    let active = true;

    const activateSession = async () => {
      try {
        const result = await startInterview(interviewId);
        if (!active) return;
        setSession(result);

        const detail = await getInterviewById(interviewId);
        if (active) {
          setAnsweredCount(
            Array.isArray(detail?.responses) ? detail.responses.length : 0
          );
        }
      } catch (requestError) {
        if (!active) return;

        setError(
          getErrorMessage(
            requestError,
            "Unable to start this interview. Please try again."
          )
        );
      }
    };

    activateSession();

    return () => {
      active = false;
    };
  }, [interviewId, navigate, retryCount]);

  useEffect(() => {
    if (!sessionId || sessionStatus === "completed") return undefined;

    let active = true;

    const connectDevices = async () => {
      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraError(
          "Camera and microphone access requires a supported browser and a secure connection."
        );
        return;
      }

      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: true,
          video: true,
        });

        if (!active) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }

        mediaStreamRef.current = stream;
        setMediaStream(stream);
      } catch (requestError) {
        if (!active) return;
        setCameraError(
          requestError?.name === "NotAllowedError"
            ? "Allow camera and microphone access in your browser to continue."
            : requestError?.message ||
                "Unable to open the camera and microphone."
        );
      }
    };

    void connectDevices();

    return () => {
      active = false;
      recordingRef.current = false;
      clearTimeout(segmentTimerRef.current);
      if (recorderRef.current?.state === "recording") {
        recorderRef.current.stop();
      }
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    };
  }, [sessionId, sessionStatus]);

  useEffect(() => {
    if (videoRef.current && mediaStream) {
      videoRef.current.srcObject = mediaStream;
    }
  }, [mediaStream]);

  // Interview clock. Starts from the server's elapsed time (0 for a new
  // interview) and ticks locally, so the user's timezone/clock never matters.
  useEffect(() => {
    if (!session || session.status === "completed") return undefined;

    let baseElapsed = Number(session.elapsed_seconds);
    if (!Number.isFinite(baseElapsed)) {
      const startedAt = parseServerTime(session.started_at);
      baseElapsed = Number.isNaN(startedAt)
        ? 0
        : (Date.now() - startedAt) / 1000;
    }
    baseElapsed = Math.max(0, baseElapsed);
    const anchor = Date.now();

    const tick = () => {
      const elapsed = Math.floor(baseElapsed + (Date.now() - anchor) / 1000);
      setElapsedSeconds(Math.min(INTERVIEW_TARGET_SECONDS, elapsed));
    };

    tick();
    const intervalId = window.setInterval(tick, 1000);

    return () => window.clearInterval(intervalId);
  }, [
    session?.interview_id,
    session?.started_at,
    session?.elapsed_seconds,
    session?.status,
  ]);

  const handleFinishInterview = useCallback(async () => {
    if (finishRequestRef.current) return;
    finishRequestRef.current = true;

    try {
      await completeInterview(interviewId);
      sessionStorage.removeItem("current_interview_id");
      navigate("/interview/finish", {
        replace: true,
        state: { interviewId },
      });
    } catch (finishError) {
      finishRequestRef.current = false;
      setError(
        getErrorMessage(
          finishError,
          "Unable to finish the interview."
        )
      );
    }
  }, [interviewId, navigate]);

  const handleToggleCamera = () => {
    const videoTracks = mediaStream?.getVideoTracks() || [];
    if (!videoTracks.length) {
      toast.error("Camera is not available.");
      return;
    }

    const nextEnabled = !isCameraEnabled;
    videoTracks.forEach((track) => {
      track.enabled = nextEnabled;
    });
    setIsCameraEnabled(nextEnabled);
  };

  const handleToggleMicrophone = () => {
    const audioTracks = mediaStream?.getAudioTracks() || [];
    if (!audioTracks.length) {
      toast.error("Microphone is not available.");
      return;
    }

    const nextEnabled = !isMicEnabled;
    audioTracks.forEach((track) => {
      track.enabled = nextEnabled;
    });
    setIsMicEnabled(nextEnabled);

    if (!nextEnabled && recordingRef.current) {
      handleStopRecording();
    }
  };

  const handleToggleSpeaker = () => {
    if (!isSpeakerMuted) {
      window.speechSynthesis?.cancel();
      setSpeechStatus("idle");
    }
    setIsSpeakerMuted((current) => !current);
  };

  useEffect(() => {
    if (
      session &&
      session.status !== "completed" &&
      elapsedSeconds >= INTERVIEW_TARGET_SECONDS
    ) {
      void handleFinishInterview();
    }
  }, [
    elapsedSeconds,
    handleFinishInterview,
    session,
  ]);

  const speakQuestion = useCallback(
    (questionText) => {
      if (isSpeakerMuted) {
        setSpeechStatus("idle");
        return;
      }

      const speech = window.speechSynthesis;
      if (!speech || typeof window.SpeechSynthesisUtterance !== "function") {
        setSpeechStatus("unavailable");
        setSpeechError(
          "Question audio is not supported by this browser. You can read the question on screen."
        );
        return;
      }

      const requestId = speechRequestRef.current + 1;
      speechRequestRef.current = requestId;
      window.clearTimeout(speechVoicesTimeoutRef.current);
      speech.cancel();
      setSpeechError("");
      setSpeechStatus("loading");

      const speak = () => {
        if (speechRequestRef.current !== requestId) return;

        const utterance = new window.SpeechSynthesisUtterance(questionText);
        const voice = getPreferredVoice(speech.getVoices(), language);
        if (voice) utterance.voice = voice;
        utterance.lang = voice?.lang || SPEECH_LOCALES[language] || "en-IN";
        utterance.rate = language === "kn" ? 0.8 : 0.95;
        utterance.pitch = 1.05;
        utterance.onstart = () => {
          if (speechRequestRef.current === requestId) {
            setSpeechStatus("speaking");
          }
        };
        utterance.onend = () => {
          if (speechRequestRef.current === requestId) {
            setSpeechStatus("spoken");
          }
        };
        utterance.onerror = (event) => {
          if (
            speechRequestRef.current !== requestId ||
            event.error === "canceled" ||
            event.error === "interrupted"
          ) {
            return;
          }
          setSpeechStatus("unavailable");
          setSpeechError(
            "The browser could not play question audio. Use the speaker button to try again."
          );
        };
        try {
          speech.speak(utterance);
        } catch (speechRequestError) {
          if (speechRequestRef.current !== requestId) return;
          setSpeechStatus("unavailable");
          setSpeechError(
            speechRequestError?.message ||
              "The browser could not play question audio. Use the speaker button to try again."
          );
        }
      };

      if (speech.getVoices().length) {
        speak();
        return;
      }

      const handleVoicesChanged = () => {
        speech.removeEventListener("voiceschanged", handleVoicesChanged);
        window.clearTimeout(speechVoicesTimeoutRef.current);
        speak();
      };
      speech.addEventListener("voiceschanged", handleVoicesChanged);
      speechVoicesTimeoutRef.current = window.setTimeout(() => {
        speech.removeEventListener("voiceschanged", handleVoicesChanged);
        speak();
      }, 1200);
    },
    [isSpeakerMuted, language]
  );

  useEffect(() => {
    if (!currentQuestionText || session?.status === "completed") return;

    const questionKey = currentQuestionId || currentQuestionText;
    if (spokenQuestionRef.current === questionKey) return;

    spokenQuestionRef.current = questionKey;
    speakQuestion(currentQuestionText);
  }, [
    currentQuestionId,
    currentQuestionText,
    session?.status,
    speakQuestion,
  ]);

  useEffect(
    () => () => {
      speechRequestRef.current += 1;
      window.clearTimeout(speechVoicesTimeoutRef.current);
      window.speechSynthesis?.cancel();
    },
    []
  );

  const enqueueTranscription = useCallback(
    (blob, questionId) => {
      if (!blob.size) return transcriptionQueueRef.current;

      const task = transcriptionQueueRef.current
        .then(async () => {
          setIsTranscribing(true);
          const result = await transcribeAnswerSegment(
            interviewId,
            questionId,
            blob,
            language
          );
          const text = result.text?.trim();
          if (text) {
            setTranscript((current) => appendText(current, text));
            setAnswer((current) => appendText(current, text));
            setTranscriptionError("");
          }
        })
        .catch((transcriptionRequestError) => {
          setTranscriptionError(
            getErrorMessage(
              transcriptionRequestError,
              "Whisper could not transcribe this audio segment. Retry recording or edit your answer."
            )
          );
        })
        .finally(() => {
          setIsTranscribing(false);
        });

      transcriptionQueueRef.current = task;
      return task;
    },
    [interviewId, language]
  );

  const startRecordingSegment = useCallback(
    (audioStream, questionId) => {
      if (!recordingRef.current) return;

      const mimeType = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/mp4",
      ].find((candidate) => MediaRecorder.isTypeSupported(candidate));
      const recorder = new MediaRecorder(
        audioStream,
        mimeType ? { mimeType } : undefined
      );
      const chunks = [];

      recorderRef.current = recorder;
      recorder.ondataavailable = (event) => {
        if (event.data.size) chunks.push(event.data);
      };
      recorder.onstop = () => {
        clearTimeout(segmentTimerRef.current);
        const blob = new Blob(chunks, {
          type: recorder.mimeType || "audio/webm",
        });
        const segmentTask = enqueueTranscription(blob, questionId);

        if (recordingRef.current) {
          startRecordingSegmentRef.current?.(audioStream, questionId);
        } else {
          void segmentTask.finally(() => {
            transcriptionQueueRef.current.finally(() =>
              setIsTranscribing(false)
            );
          });
        }
      };

      recorder.start();
      segmentTimerRef.current = window.setTimeout(() => {
        if (recorder.state === "recording") recorder.stop();
      }, TRANSCRIPTION_SEGMENT_MS);
    },
    [enqueueTranscription]
  );

  useEffect(() => {
    startRecordingSegmentRef.current = startRecordingSegment;
    return () => {
      startRecordingSegmentRef.current = null;
    };
  }, [startRecordingSegment]);

  const handleStartRecording = () => {
    const questionId = session?.current_question?.id;
    if (!questionId || !mediaStream) {
      setTranscriptionError(
        "The camera, microphone, and interview question must be ready before recording."
      );
      return;
    }
    if (!window.MediaRecorder) {
      setTranscriptionError(
        "Audio recording is not supported by this browser."
      );
      return;
    }

    const audioTracks = mediaStream.getAudioTracks();
    if (!audioTracks.some((track) => track.readyState === "live")) {
      setTranscriptionError(
        "The microphone is not active. Allow microphone access and try again."
      );
      return;
    }

    const audioStream = new MediaStream(audioTracks);
    recordingRef.current = true;
    setAnswerSubmitted(false);
    setTranscriptionError("");
    setIsRecording(true);
    startRecordingSegment(audioStream, questionId);
  };

  const handleStopRecording = () => {
    recordingRef.current = false;
    setIsRecording(false);
    clearTimeout(segmentTimerRef.current);
    if (recorderRef.current?.state === "recording") {
      recorderRef.current.stop();
    } else {
      void transcriptionQueueRef.current.finally(() =>
        setIsTranscribing(false)
      );
    }
  };

  const handleSubmitAnswer = async () => {
    const questionId = session?.current_question?.id;
    const responseText = answer.trim();
    if (!questionId || !responseText || isRecording || isTranscribing) return;

    setIsSubmitting(true);
    setTranscriptionError("");
    try {
      await submitInterviewAnswer(interviewId, questionId, responseText);
      setAnswerSubmitted(true);
      setAnsweredCount((count) => count + 1);
      toast.success("Your answer has been saved.");
    } catch (submitError) {
      setTranscriptionError(
        getErrorMessage(submitError, "Unable to submit your answer.")
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleNextQuestion = async () => {
    setIsLoadingNext(true);
    setError("");
    try {
      const nextSession = await startInterview(interviewId);
      setSession(nextSession);
      setTranscript("");
      setAnswer("");
      setAnswerSubmitted(false);
      setTranscriptionError("");
      if (nextSession.status === "completed") {
        toast.success("Interview completed.");
      }
    } catch (nextError) {
      setError(
        getErrorMessage(nextError, "Unable to load the next question.")
      );
    } finally {
      setIsLoadingNext(false);
    }
  };

  const handlePlayQuestion = () => {
    const questionText = session?.current_question?.question_text;
    if (questionText) speakQuestion(questionText);
  };

  if (!interviewId) return null;

  if (error && !session) {
    return (
      <main className="interview-page">
        <section className="interview-shell">
          <div className="preparation-error" role="alert">
            <ShieldCheck size={28} />
            <h2>Unable to start</h2>
            <p>{error}</p>
            <div className="interview-room-actions">
              <button
                type="button"
                className="preparation-primary-button"
                onClick={() => {
                  setError("");
                  setRetryCount((count) => count + 1);
                }}
              >
                Try again
              </button>
              <button
                type="button"
                className="preparation-back-button"
                onClick={() => navigate("/interview", { replace: true })}
              >
                Back to interview setup
              </button>
            </div>
          </div>
        </section>
      </main>
    );
  }

  if (!session) {
    return (
      <main className="interview-page">
        <section className="interview-shell">
          <p className="interview-description" role="status">
            Connecting to your interview session...
          </p>
        </section>
      </main>
    );
  }

  const question = session.current_question;
  const questionIndex =
    question?.question_index || session.current_question_index;
  const totalQuestions = session.total_questions || MIN_ANSWERS_TO_FINISH;
  const remainingSeconds = Math.max(
    0,
    INTERVIEW_TARGET_SECONDS - elapsedSeconds
  );
  const isTimeLow = remainingSeconds < TIMER_WARNING_SECONDS;
  const timerProgress = remainingSeconds / INTERVIEW_TARGET_SECONDS;
  const ringOffset = RING_CIRCUMFERENCE * (1 - timerProgress);
  const candidateLevel = describeCandidateLevel(session.candidate_level);
  const canSubmit = Boolean(
    answer.trim() &&
      answerSubmitted === false &&
      !isRecording &&
      !isTranscribing &&
      !isSubmitting
  );
  const canFinishInterview =
    answeredCount >= MIN_ANSWERS_TO_FINISH ||
    elapsedSeconds >= INTERVIEW_TARGET_SECONDS;

  let aiState = { key: "idle", label: "Ready" };
  if (isAiSpeaking) aiState = { key: "speaking", label: "Speaking" };
  else if (speechStatus === "loading")
    aiState = { key: "thinking", label: "Preparing" };
  else if (isRecording) aiState = { key: "listening", label: "Listening" };
  else if (isTranscribing)
    aiState = { key: "thinking", label: "Transcribing" };

  return (
    <main className="interview-page interview-room-page rm-page">
      {/* rising horizon arc behind the room (decorative) */}
      <span className="rm-horizon" aria-hidden="true">
        <span className="rm-horizon__ring" />
      </span>

      {/* ---------- Floating header (same pill as the other interview pages) ---------- */}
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
          <div className="interview-status">
            <span className="interview-status__dot" />
            {isComplete ? "Completed" : "Interview in progress"}
          </div>
          <UserMenu />
        </div>
      </header>

      <section className="rm-layout">
        {/* ================= STATUS BAR: role · question track · clock ================= */}
        <div className="rm-bar">
          <div className="rm-bar__role">
            <span className="rm-role">
              <ShieldCheck size={15} />
              <span>{session.role || "AI Interview"}</span>
            </span>
          </div>

          <div
            className="rm-track"
            role="progressbar"
            aria-valuenow={questionIndex}
            aria-valuemin={0}
            aria-valuemax={totalQuestions}
            aria-label="Interview question progress"
          >
            {Array.from({ length: totalQuestions }).map((_, index) => {
              const step = index + 1;
              const state = isComplete
                ? "done"
                : step < questionIndex
                  ? "done"
                  : step === questionIndex
                    ? "current"
                    : "todo";
              return (
                <span key={step} className="rm-track__step">
                  <span className={`rm-track__node rm-track__node--${state}`}>
                    {state === "done" ? (
                      <Check size={13} strokeWidth={3} />
                    ) : (
                      step
                    )}
                  </span>
                  {step < totalQuestions && (
                    <span
                      className={`rm-track__line ${
                        state === "done" ? "rm-track__line--done" : ""
                      }`}
                    />
                  )}
                </span>
              );
            })}
          </div>

          <div
            className={`rm-clock ${isTimeLow ? "rm-clock--low" : ""}`}
            role="timer"
            aria-label={`Time remaining ${formatTime(remainingSeconds)}`}
          >
            <svg viewBox="0 0 120 120" aria-hidden="true">
              <circle
                className="rm-clock__track"
                cx="60"
                cy="60"
                r={RING_RADIUS}
              />
              <circle
                className="rm-clock__value"
                cx="60"
                cy="60"
                r={RING_RADIUS}
                strokeDasharray={RING_CIRCUMFERENCE}
                strokeDashoffset={ringOffset}
              />
            </svg>
            <div>
              <strong>{formatTime(remainingSeconds)}</strong>
              <span>REMAINING</span>
            </div>
          </div>
        </div>

        <div className="rm-grid">
          {/* ================= MAIN STAGE ================= */}
          <section className="rm-main">
            {isComplete ? (
              <div className="rm-complete">
                <CheckCircle2 size={44} />
                <p className="rm-eyebrow">INTERVIEW COMPLETE</p>
                <h1>Thank you for your time.</h1>
                <p>
                  Your answers have been saved. Evaluation and reporting will
                  be available in a later project stage.
                </p>
                <button
                  type="button"
                  className="rm-btn rm-btn--primary"
                  onClick={() => navigate("/candidate/profile")}
                >
                  Return to profile
                </button>
              </div>
            ) : !question ? (
              <div className="rm-complete" role="status">
                <LoaderCircle size={32} className="spin-icon" />
                <p>Preparing your next question...</p>
              </div>
            ) : (
              <>
                {/* AI interviewer heading */}
                <div className="rm-stage-head">
                  <div
                    className={`rm-avatar rm-avatar--${aiState.key} ${
                      isAiSpeaking ? "rm-avatar--speaking" : ""
                    }`}
                    aria-hidden="true"
                  >
                    <span className="rm-avatar__ring rm-avatar__ring--1" />
                    <span className="rm-avatar__ring rm-avatar__ring--2" />
                    <span className="rm-avatar__ring rm-avatar__ring--3" />
                    <span className="rm-avatar__core">
                      <Bot size={30} strokeWidth={1.8} />
                    </span>
                  </div>

                  <div className="rm-stage-head__text">
                    <span className="rm-eyebrow">AI INTERVIEWER</span>
                    <p>
                      Question {question.question_index}
                      <span> of {totalQuestions}</span>
                    </p>
                  </div>

                  <div
                    className={`rm-wave ${isAiSpeaking ? "rm-wave--on" : ""}`}
                    aria-hidden="true"
                  >
                    {Array.from({ length: 9 }).map((_, index) => (
                      <i key={index} style={{ "--i": index }} />
                    ))}
                  </div>

                  <div className="rm-stage-head__right">
                    <span
                      className={`rm-pill rm-pill--${aiState.key}`}
                      role="status"
                    >
                      <span className="rm-pill__dot" />
                      {aiState.label}
                    </span>
                    <span className="rm-lang">{language.toUpperCase()}</span>
                  </div>
                </div>

                {/* Question card */}
                <section className="rm-question">
                  <div className="rm-question__body">
                    <div className="rm-question__meta">
                      <span className="rm-chip rm-chip--topic">
                        {question.topic}
                      </span>
                      {question.question_type && (
                        <span className="rm-chip">
                          {String(question.question_type).replace("_", " ")}
                        </span>
                      )}
                      {question.difficulty && (
                        <span
                          className={`rm-chip rm-chip--${question.difficulty}`}
                        >
                          {question.difficulty}
                        </span>
                      )}
                    </div>
                    <h1>{question.question_text}</h1>
                    {candidateLevel && (
                      <p className="rm-question__hint">
                        <Sparkles size={14} />
                        Tailored to your resume ·{" "}
                        {candidateLevel.isExperienced
                          ? candidateLevel.detail
                          : "Fresher level"}
                      </p>
                    )}
                  </div>
                  <button
                    type="button"
                    className="rm-icon-btn"
                    onClick={handlePlayQuestion}
                    aria-label="Replay interview question"
                    title="Replay question"
                  >
                    <Volume2 size={19} />
                  </button>
                </section>

                {speechError ? (
                  <p className="rm-note rm-note--error" role="status">
                    {speechError}
                  </p>
                ) : speechStatus === "loading" ? (
                  <p className="rm-note" role="status">
                    Preparing question audio...
                  </p>
                ) : speechStatus === "spoken" ? (
                  <p className="rm-note" role="status">
                    Question read aloud. Use the speaker button to replay.
                  </p>
                ) : null}

                {/* Answer panel */}
                <section className="rm-answer">
                  <label className="rm-answer__label" htmlFor="candidate-answer">
                    YOUR ANSWER
                    {isRecording && <span className="rm-live">LIVE</span>}
                  </label>

                  <textarea
                    id="candidate-answer"
                    className="rm-answer__input"
                    placeholder={
                      isRecording
                        ? "Speak now — your words appear here..."
                        : "Record an answer or type your response here..."
                    }
                    value={answer}
                    onChange={(event) => setAnswer(event.target.value)}
                    disabled={answerSubmitted || isSubmitting}
                    rows={5}
                  />

                  <div className="rm-answer__status" aria-live="polite">
                    {isRecording ? (
                      <span className="rm-answer__rec">
                        <span />
                        Recording · Whisper updates every 5 seconds
                      </span>
                    ) : isTranscribing ? (
                      <span>
                        <LoaderCircle size={15} className="spin-icon" />
                        Transcribing the last audio segment...
                      </span>
                    ) : transcript ? (
                      <span>
                        Transcript ready. Review or edit it before submitting.
                      </span>
                    ) : (
                      <span>Audio is processed by Whisper in short segments.</span>
                    )}
                  </div>

                  {transcriptionError && (
                    <p className="rm-error" role="alert">
                      {transcriptionError}
                    </p>
                  )}

                  {hasFaceCountIssue && (
                    <p className="rm-error" role="alert">
                      {faceCount > 1
                        ? "Please continue when only one person is visible."
                        : "Please keep your face in view to continue."}
                    </p>
                  )}

                  <div className="rm-actions">
                    {!isRecording ? (
                      <button
                        type="button"
                        className="rm-btn rm-btn--ghost"
                        onClick={handleStartRecording}
                        disabled={
                          !isCameraReady ||
                          !question ||
                          answerSubmitted ||
                          isSubmitting ||
                          isQuestionAudioActive ||
                          !isSingleCandidateVisible
                        }
                      >
                        <Mic size={17} />
                        Start recording
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="rm-btn rm-btn--danger"
                        onClick={handleStopRecording}
                      >
                        <MicOff size={17} />
                        Stop recording
                      </button>
                    )}

                    {answerSubmitted ? (
                      <button
                        type="button"
                        className="rm-btn rm-btn--primary"
                        onClick={
                          answeredCount >= MIN_ANSWERS_TO_FINISH
                            ? handleFinishInterview
                            : handleNextQuestion
                        }
                        disabled={isLoadingNext || !isSingleCandidateVisible}
                      >
                        {isLoadingNext ? (
                          <LoaderCircle size={17} className="spin-icon" />
                        ) : (
                          <Send size={17} />
                        )}
                        {isLoadingNext
                          ? "Preparing..."
                          : answeredCount >= MIN_ANSWERS_TO_FINISH
                            ? "Finish interview"
                            : "Next question"}
                      </button>
                    ) : (
                      <button
                        type="button"
                        className="rm-btn rm-btn--primary"
                        onClick={handleSubmitAnswer}
                        disabled={!canSubmit || !isSingleCandidateVisible}
                      >
                        {isSubmitting ? (
                          <LoaderCircle size={17} className="spin-icon" />
                        ) : (
                          <Send size={17} />
                        )}
                        {isSubmitting ? "Submitting..." : "Submit answer"}
                      </button>
                    )}
                  </div>
                </section>
              </>
            )}
          </section>

          {/* ================= SIDE: camera + session ================= */}
          <aside className="rm-side">
            <section className="rm-card rm-camera">
              <div className="rm-camera__frame">
                {mediaStream && !isComplete ? (
                  <video
                    ref={videoRef}
                    className="rm-camera__video"
                    autoPlay
                    muted
                    playsInline
                  />
                ) : (
                  <div className="rm-camera__placeholder">
                    {isComplete ? (
                      <CheckCircle2 size={24} />
                    ) : (
                      <LoaderCircle size={24} className="spin-icon" />
                    )}
                    <span>
                      {isComplete
                        ? "Camera stopped"
                        : cameraError || "Connecting camera..."}
                    </span>
                  </div>
                )}

                {mediaStream && !isComplete && (
                  <span
                    className={`rm-camera__scan ${
                      isSingleCandidateVisible ? "is-ok" : ""
                    }`}
                    aria-hidden="true"
                  />
                )}

                {isRecording && (
                  <span className="rm-rec">
                    <span />
                    REC
                  </span>
                )}
              </div>
              <div className="rm-camera__status">
                <span className="rm-camera__state">
                  <span
                    className={`rm-dot ${isCameraReady ? "rm-dot--ready" : ""}`}
                  />
                  Camera {isCameraReady ? "active" : "waiting"}
                </span>
                <span className="rm-camera__faces">
                  {isComplete
                    ? "Session ended"
                    : isFaceDetectionLoading
                    ? "Checking..."
                    : faceDetectionError
                      ? "Face check unavailable"
                      : faceCount === 1
                        ? "1 person"
                        : faceCount === null
                          ? "No face check"
                          : `${faceCount} people`}
                </span>
              </div>
            </section>

            {/* Control dock (sits under the camera) */}
            {!isComplete && question && (
            <div className="rm-dock" aria-label="Interview controls">
              <button
                type="button"
                className={`rm-dock__btn ${
                  !isMicEnabled ? "rm-dock__btn--muted" : ""
                }`}
                onClick={handleToggleMicrophone}
                aria-label={isMicEnabled ? "Mute microphone" : "Unmute microphone"}
                title={isMicEnabled ? "Mute microphone" : "Unmute microphone"}
              >
                {isMicEnabled ? <Mic size={18} /> : <MicOff size={18} />}
                <span>Mic</span>
              </button>

              <button
                type="button"
                className={`rm-dock__btn ${
                  !isCameraEnabled ? "rm-dock__btn--muted" : ""
                }`}
                onClick={handleToggleCamera}
                aria-label={isCameraEnabled ? "Turn camera off" : "Turn camera on"}
                title={isCameraEnabled ? "Turn camera off" : "Turn camera on"}
              >
                {isCameraEnabled ? <Camera size={18} /> : <CameraOff size={18} />}
                <span>Camera</span>
              </button>

              <button
                type="button"
                className={`rm-dock__btn ${
                  isSpeakerMuted ? "rm-dock__btn--muted" : ""
                }`}
                onClick={handleToggleSpeaker}
                aria-label={isSpeakerMuted ? "Enable speaker" : "Mute speaker"}
                title={isSpeakerMuted ? "Enable speaker" : "Mute speaker"}
              >
                {isSpeakerMuted ? <VolumeX size={18} /> : <Volume2 size={18} />}
                <span>Speaker</span>
              </button>

              <button
                type="button"
                className="rm-dock__btn rm-dock__btn--end"
                onClick={() => {
                  if (!canFinishInterview) {
                    toast.info(
                      `Finish becomes available after ${MIN_ANSWERS_TO_FINISH} answers or 10 minutes (${answeredCount}/${MIN_ANSWERS_TO_FINISH} answers).`
                    );
                    return;
                  }
                  void handleFinishInterview();
                }}
                aria-label="End interview"
                title={
                  canFinishInterview
                    ? "End interview"
                    : `Available after ${MIN_ANSWERS_TO_FINISH} answers or 10 minutes`
                }
              >
                <PhoneOff size={18} />
                <span>End</span>
              </button>
            </div>
            )}

            {hasFaceCountIssue && (
              <div className="rm-alert" role="alert">
                <AlertTriangle size={17} />
                {faceCount > 1
                  ? "More than one person is visible. Please continue alone."
                  : "No person is visible. Keep your face in the camera."}
              </div>
            )}

            {(cameraError || faceDetectionError) && (
              <p className="rm-error" role="alert">
                {cameraError || faceDetectionError}
              </p>
            )}

            <section className="rm-card rm-session">
              <div className="rm-session__row">
                <span>ELAPSED</span>
                <strong>{formatTime(elapsedSeconds)}</strong>
              </div>
              <div className="rm-session__row">
                <span>TOTAL</span>
                <strong>{formatTime(INTERVIEW_TARGET_SECONDS)}</strong>
              </div>
              <div className="rm-session__row">
                <span>ANSWERED</span>
                <strong>
                  {answeredCount}/{MIN_ANSWERS_TO_FINISH}
                </strong>
              </div>
            </section>

            {candidateLevel && (
              <section className="rm-card rm-level">
                <div
                  className={`rm-level__icon ${
                    candidateLevel.isExperienced ? "rm-level__icon--exp" : ""
                  }`}
                >
                  {candidateLevel.isExperienced ? (
                    <Briefcase size={18} />
                  ) : (
                    <GraduationCap size={18} />
                  )}
                </div>
                <div className="rm-level__body">
                  <span>PROFILE FROM RESUME</span>
                  <strong>{candidateLevel.title}</strong>
                  <em>{candidateLevel.detail}</em>
                </div>
              </section>
            )}

            <div className="rm-privacy">
              <Clock3 size={15} />
              Audio chunks are sent to Groq Whisper for transcription and
              are not stored by this app.
            </div>
          </aside>
        </div>
      </section>
    </main>
  );
};

export default InterviewRoomPage;