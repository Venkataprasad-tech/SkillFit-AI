import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Camera,
  CameraOff,
  CheckCircle2,
  Clock3,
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

const TRANSCRIPTION_SEGMENT_MS = 5000;
const INTERVIEW_TARGET_SECONDS = 15 * 60;
const SPEECH_LOCALES = { en: "en-IN", kn: "kn-IN", hi: "hi-IN" };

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
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(
    remainingSeconds
  ).padStart(2, "0")}`;
};

const getErrorMessage = (error, fallback) => {
  const detail = error?.response?.data?.detail;
  return typeof detail === "string" ? detail : error?.message || fallback;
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

  useEffect(() => {
    if (!session?.started_at || session.status === "completed") {
      return undefined;
    }

    const startedAt = new Date(session.started_at).getTime();
    const intervalId = window.setInterval(() => {
      setElapsedSeconds(
        Math.max(0, Math.floor((Date.now() - startedAt) / 1000))
      );
    }, 1000);

    return () => window.clearInterval(intervalId);
  }, [session?.started_at, session?.status]);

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
  const questionIndex = question?.question_index || session.current_question_index;
  const remainingSeconds = Math.max(
    0,
    INTERVIEW_TARGET_SECONDS - elapsedSeconds
  );
  const canSubmit = Boolean(
    answer.trim() &&
      answerSubmitted === false &&
      !isRecording &&
      !isTranscribing &&
      !isSubmitting
  );
  const canFinishInterview =
    answeredCount >= 5 ||
    elapsedSeconds >= INTERVIEW_TARGET_SECONDS;

  return (
    <main className="interview-page interview-room-page">
      <div className="interview-bg interview-bg--blue" aria-hidden="true" />
      <div className="interview-bg interview-bg--purple" aria-hidden="true" />
      <div className="interview-grid" aria-hidden="true" />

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
              Smart Workforce Assessment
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

      <section className="interview-room-layout">
        <aside className="interview-room-sidebar">
          <section className="room-camera-card">
            <div className="room-camera-preview">
              {mediaStream && !isComplete ? (
                <video
                  ref={videoRef}
                  className="camera-preview-video"
                  autoPlay
                  muted
                  playsInline
                />
              ) : (
                <div className="camera-preview-placeholder">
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
              {isRecording && (
                <span className="room-recording-badge">
                  <span />
                  REC
                </span>
              )}
            </div>
            <div className="room-camera-status">
              <span>
                <span
                  className={`room-status-dot ${
                    isCameraReady ? "room-status-dot--ready" : ""
                  }`}
                />
                Camera {isCameraReady ? "active" : "waiting"}
              </span>
              <span>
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

          {hasFaceCountIssue && (
            <div className="room-multiple-faces-warning" role="alert">
              <AlertTriangle size={17} />
              {faceCount > 1
                ? "More than one person is visible. Please continue alone."
                : "No person is visible. Keep your face in the camera."}
            </div>
          )}

          {(cameraError || faceDetectionError) && (
            <p className="device-error" role="alert">
              {cameraError || faceDetectionError}
            </p>
          )}

          <section className="room-progress-card">
            <div className="room-timer-grid">
              <div>
                <span>ELAPSED</span>
                <strong>{formatTime(elapsedSeconds)}</strong>
              </div>
              <div>
                <span>REMAINING</span>
                <strong>{formatTime(remainingSeconds)}</strong>
              </div>
            </div>
            <div
              className="room-progress-track"
              role="progressbar"
              aria-valuenow={questionIndex}
              aria-valuemin={0}
              aria-valuemax={session.total_questions}
              aria-label="Interview question progress"
            >
              <span
                style={{
                  width: `${
                    (questionIndex / session.total_questions) * 100
                  }%`,
                }}
              />
            </div>
            <div className="room-question-count">
              Q{questionIndex} asked
              <span>
                {questionIndex}/{session.total_questions}
              </span>
            </div>
          </section>

          <div className="room-role-chip">
            <ShieldCheck size={16} />
            {session.role || "AI Interview"}
          </div>
        </aside>

        <section className="interview-room-main">
          {isComplete ? (
            <div className="room-complete-card">
              <CheckCircle2 size={42} />
              <p className="preparation-eyebrow">INTERVIEW COMPLETE</p>
              <h1>Thank you for your time.</h1>
              <p>
                Your answers have been saved. Evaluation and reporting will
                be available in a later project stage.
              </p>
              <button
                type="button"
                className="preparation-primary-button"
                onClick={() => navigate("/candidate/profile")}
              >
                Return to profile
              </button>
            </div>
          ) : !question ? (
            <div className="room-complete-card" role="status">
              <LoaderCircle size={32} className="spin-icon" />
              <p>Preparing your next question...</p>
            </div>
          ) : (
            <>
              <div className="room-ai-heading">
                <div className="room-ai-avatar">
                  <Sparkles size={20} />
                </div>
                <div>
                  <span>AI INTERVIEWER</span>
                  <p>Question {question.question_index}</p>
                </div>
                <div className="room-ai-heading__actions">
                  <span className="room-language-badge">
                    {language.toUpperCase()}
                  </span>
                  {speechStatus === "speaking" && (
                    <span className="room-speech-status" role="status">
                      AI speaking
                    </span>
                  )}
                  {isRecording ? (
                    <span className="room-speech-status room-speech-status--listening" role="status">
                      Listening
                    </span>
                  ) : isTranscribing ? (
                    <span className="room-speech-status" role="status">
                      Transcribing
                    </span>
                  ) : null}
                </div>
              </div>

              <section className="room-question-card">
                <div>
                  <p className="preparation-eyebrow">{question.topic}</p>
                  <h1>{question.question_text}</h1>
                </div>
                <button
                  type="button"
                  className="room-question-audio"
                  onClick={handlePlayQuestion}
                  aria-label="Replay interview question"
                  title="Replay question"
                >
                  <Volume2 size={19} />
                </button>
              </section>
              {speechError ? (
                <p className="room-speech-error" role="status">
                  {speechError}
                </p>
              ) : speechStatus === "loading" ? (
                <p className="room-speech-status" role="status">
                  Preparing question audio...
                </p>
              ) : speechStatus === "spoken" ? (
                <p className="room-speech-status" role="status">
                  Question read aloud. Use the speaker button to replay.
                </p>
              ) : null}

              <label className="room-answer-label" htmlFor="candidate-answer">
                YOUR ANSWER
                {isRecording && <span className="room-live-indicator">LIVE</span>}
              </label>

              <textarea
                id="candidate-answer"
                className="room-answer-input"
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

              <div className="room-transcription-status" aria-live="polite">
                {isRecording ? (
                  <span className="room-recording-text">
                    <span />
                    Recording · Whisper updates every 5 seconds
                  </span>
                ) : isTranscribing ? (
                  <span>
                    <LoaderCircle size={15} className="spin-icon" />
                    Transcribing the last audio segment...
                  </span>
                ) : transcript ? (
                  <span>Transcript ready. Review or edit it before submitting.</span>
                ) : (
                  <span>Audio is processed by Whisper in short segments.</span>
                )}
              </div>

              {transcriptionError && (
                <p className="device-error" role="alert">
                  {transcriptionError}
                </p>
              )}

              {hasFaceCountIssue && (
                <p className="face-count-warning" role="alert">
                  {faceCount > 1
                    ? "Please continue when only one person is visible."
                    : "Please keep your face in view to continue."}
                </p>
              )}

              <div className="room-answer-actions">
                {!isRecording ? (
                  <button
                    type="button"
                    className="room-record-button"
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
                    className="room-record-button room-record-button--active"
                    onClick={handleStopRecording}
                  >
                    <MicOff size={17} />
                    Stop recording
                  </button>
                )}

                {answerSubmitted ? (
                  <button
                    type="button"
                    className="preparation-primary-button room-submit-button"
                    onClick={
                      answeredCount >= 5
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
                      : answeredCount >= 5
                        ? "Finish interview"
                        : "Next question"}
                  </button>
                ) : (
                  <button
                    type="button"
                    className="preparation-primary-button room-submit-button"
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

              <div className="room-control-dock" aria-label="Interview controls">
                <button
                  type="button"
                  className={`room-control-button ${
                    !isMicEnabled ? "room-control-button--muted" : ""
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
                  className={`room-control-button ${
                    !isCameraEnabled ? "room-control-button--muted" : ""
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
                  className={`room-control-button ${
                    isSpeakerMuted ? "room-control-button--muted" : ""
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
                  className="room-control-button room-control-button--end"
                  onClick={() => {
                    if (!canFinishInterview) {
                      toast.info(
                        `Finish becomes available after 5 answers or 15 minutes (${answeredCount}/5 answers).`
                      );
                      return;
                    }
                    void handleFinishInterview();
                  }}
                  aria-label="End interview"
                  title={
                    canFinishInterview
                      ? "End interview"
                      : "Available after 5 answers or 15 minutes"
                  }
                >
                  <PhoneOff size={18} />
                  <span>End</span>
                </button>
              </div>

              <div className="room-privacy-note">
                <Clock3 size={15} />
                Audio chunks are sent to Groq Whisper for transcription and
                are not stored by this app.
              </div>
            </>
          )}
        </section>
      </section>
    </main>
  );
};

export default InterviewRoomPage;
