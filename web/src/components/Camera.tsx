import { useRef, useState, useEffect, useCallback } from "react";

interface CameraProps {
  onCapture: (imageData: string) => void;
  onDone?: () => void;
  disabled?: boolean;
  pageCount?: number;
}

export default function Camera({ onCapture, onDone, disabled, pageCount = 0 }: CameraProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [facingMode, setFacingMode] = useState<"environment" | "user">("environment");
  const [rotation, setRotation] = useState<0 | 90 | 180 | 270>(0);
  const [showFlash, setShowFlash] = useState(false);

  const startCamera = useCallback(async () => {
    try {
      // Stop any existing stream
      if (stream) {
        stream.getTracks().forEach((track) => track.stop());
      }

      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode,
          width: { ideal: 1920 },
          height: { ideal: 1080 },
        },
        audio: false,
      });

      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
      setError(null);
    } catch (err) {
      console.error("Camera error:", err);
      if (err instanceof Error) {
        if (err.name === "NotAllowedError") {
          setError("Camera access denied. Please allow camera access in your browser settings.");
        } else if (err.name === "NotFoundError") {
          setError("No camera found on this device.");
        } else {
          setError(`Camera error: ${err.message}`);
        }
      }
    }
  }, [facingMode, stream]);

  useEffect(() => {
    startCamera();

    return () => {
      if (stream) {
        stream.getTracks().forEach((track) => track.stop());
      }
    };
  }, [facingMode]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleCapture = () => {
    if (!videoRef.current || !canvasRef.current) return;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Trigger flash animation
    setShowFlash(true);
    setTimeout(() => setShowFlash(false), 150);

    // For 90 or 270 degree rotations, swap width and height
    const isRotated90or270 = rotation === 90 || rotation === 270;
    canvas.width = isRotated90or270 ? video.videoHeight : video.videoWidth;
    canvas.height = isRotated90or270 ? video.videoWidth : video.videoHeight;

    // Apply rotation (negative to correct orientation, not add to it)
    ctx.translate(canvas.width / 2, canvas.height / 2);
    ctx.rotate((-rotation * Math.PI) / 180);
    ctx.drawImage(video, -video.videoWidth / 2, -video.videoHeight / 2);

    // Get as base64 JPEG
    const imageData = canvas.toDataURL("image/jpeg", 0.9);
    onCapture(imageData);
  };

  const cycleRotation = () => {
    setRotation((prev) => {
      const next = (prev + 90) % 360;
      return next as 0 | 90 | 180 | 270;
    });
  };

  const toggleCamera = () => {
    setFacingMode((prev) => (prev === "environment" ? "user" : "environment"));
  };

  if (error) {
    return (
      <div className="card" style={{ textAlign: "center" }}>
        <p style={{ color: "var(--error)", marginBottom: 16 }}>{error}</p>
        <button onClick={startCamera}>Try Again</button>
      </div>
    );
  }

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        height: "calc(100vh - 180px)", // Leave room for header and button
        maxHeight: "calc(100dvh - 180px)", // Use dynamic viewport height on mobile
      }}
    >
      <div
        style={{
          position: "relative",
          flex: 1,
          minHeight: 0,
          borderRadius: "var(--border-radius)",
          overflow: "hidden",
          background: "#000",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          style={{
            maxWidth: "100%",
            maxHeight: "100%",
            objectFit: "contain",
          }}
        />

        {/* Rotation button - shows "Aa" rotated to indicate output orientation */}
        <button
          onClick={cycleRotation}
          style={{
            position: "absolute",
            top: 12,
            left: 12,
            padding: 8,
            borderRadius: 8,
            minWidth: 44,
            height: 44,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 6,
            background: "rgba(0,0,0,0.6)",
            fontSize: 16,
            fontWeight: 600,
          }}
          title={`Rotate output (${rotation}°)`}
        >
          <span style={{ transform: `rotate(${rotation}deg)`, display: "inline-block" }}>
            Aa
          </span>
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <path d="M21 12a9 9 0 11-9-9" />
            <polyline points="21 3 21 9 15 9" />
          </svg>
        </button>

        {/* Camera switch button */}
        <button
          onClick={toggleCamera}
          style={{
            position: "absolute",
            top: 12,
            right: 12,
            padding: 8,
            borderRadius: "50%",
            width: 44,
            height: 44,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            background: "rgba(0,0,0,0.5)",
          }}
          title="Switch camera"
        >
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
          >
            <path d="M16 3h5v5M8 21H3v-5" />
            <path d="M21 3L3 21" />
          </svg>
        </button>

        {/* Shutter flash overlay */}
        {showFlash && (
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: "white",
              opacity: 0.8,
              pointerEvents: "none",
            }}
          />
        )}
      </div>

      {/* Hidden canvas for capture */}
      <canvas ref={canvasRef} style={{ display: "none" }} />

      {/* Controls */}
      <div style={{ paddingTop: 12, paddingBottom: 8, flexShrink: 0 }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 24 }}>
          {/* Page count */}
          <div style={{ minWidth: 80, textAlign: "center" }}>
            {pageCount > 0 && (
              <span
                style={{
                  background: "var(--accent)",
                  padding: "6px 12px",
                  borderRadius: 16,
                  fontSize: 14,
                  fontWeight: 600,
                  whiteSpace: "nowrap",
                }}
              >
                {pageCount} {pageCount === 1 ? "page" : "pages"}
              </span>
            )}
          </div>

          {/* Capture button */}
          <button
            onClick={handleCapture}
            disabled={disabled || !stream}
            style={{
              width: 72,
              height: 72,
              borderRadius: "50%",
              padding: 0,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <div
              style={{
                width: 56,
                height: 56,
                borderRadius: "50%",
                border: "3px solid white",
              }}
            />
          </button>

          {/* Done button */}
          <div style={{ minWidth: 80, textAlign: "center" }}>
            {pageCount > 0 && onDone && (
              <button
                onClick={onDone}
                style={{
                  padding: "8px 16px",
                  fontSize: 14,
                  borderRadius: 8,
                }}
              >
                Done
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
