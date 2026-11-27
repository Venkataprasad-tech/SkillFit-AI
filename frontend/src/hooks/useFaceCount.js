import { useEffect, useState } from "react";

const WASM_PATH =
  "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.2.3/wasm";
const MODEL_PATH = `${import.meta.env.BASE_URL}models/blaze_face_short_range.tflite`;

const useFaceCount = (videoRef, enabled, retryKey = 0) => {
  const [faceCount, setFaceCount] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!enabled) {
      return undefined;
    }

    let detector;
    let frameId;
    let disposed = false;
    let lastDetectionAt = 0;
    let previousVideoTime = -1;

    const detectFaces = (timestamp) => {
      const video = videoRef.current;

      if (
        detector &&
        video?.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA &&
        video.currentTime !== previousVideoTime &&
        timestamp - lastDetectionAt >= 400
      ) {
        previousVideoTime = video.currentTime;
        lastDetectionAt = timestamp;

        const result = detector.detectForVideo(video, timestamp);
        const count = result.detections.length;
        setFaceCount((current) => (current === count ? current : count));
      }

      if (!disposed) {
        frameId = requestAnimationFrame(detectFaces);
      }
    };

    const initialize = async () => {
      setIsLoading(true);
      setError("");
      setFaceCount(null);

      try {
        const { FaceDetector, FilesetResolver } = await import(
          "@mediapipe/tasks-vision"
        );
        const fileset = await FilesetResolver.forVisionTasks(WASM_PATH);
        const faceDetector = await FaceDetector.createFromOptions(fileset, {
          baseOptions: {
            modelAssetPath: MODEL_PATH,
          },
          runningMode: "VIDEO",
          minDetectionConfidence: 0.65,
        });

        if (disposed) {
          faceDetector.close();
          return;
        }

        detector = faceDetector;
        frameId = requestAnimationFrame(detectFaces);
      } catch (initializationError) {
        if (!disposed) {
          setError(
            initializationError?.message ||
              "Face detection could not be initialized."
          );
        }
      } finally {
        if (!disposed) {
          setIsLoading(false);
        }
      }
    };

    initialize();

    return () => {
      disposed = true;
      cancelAnimationFrame(frameId);
      detector?.close();
    };
  }, [enabled, retryKey, videoRef]);

  return { faceCount, isLoading, error };
};

export default useFaceCount;
