import { useState, useEffect } from "react";
import Camera from "./components/Camera";
import { quickSave, checkHealth } from "./lib/api";

type AppState =
  | { stage: "camera"; images: string[] }
  | { stage: "submitting"; imageCount: number }
  | { stage: "done"; imageCount: number }
  | { stage: "error"; message: string };

export default function App() {
  const [state, setState] = useState<AppState>({ stage: "camera", images: [] });
  const [serverStatus, setServerStatus] = useState<"checking" | "online" | "offline">("checking");

  useEffect(() => {
    checkHealth()
      .then(() => setServerStatus("online"))
      .catch(() => setServerStatus("offline"));
  }, []);

  const handleCapture = (imageData: string) => {
    if (state.stage === "camera") {
      setState({ stage: "camera", images: [...state.images, imageData] });
    }
  };

  const handleDone = async () => {
    if (state.stage === "camera" && state.images.length > 0) {
      const imageCount = state.images.length;
      setState({ stage: "submitting", imageCount });

      try {
        await quickSave(state.images);
        setState({ stage: "done", imageCount });
      } catch (error) {
        setState({
          stage: "error",
          message: error instanceof Error ? error.message : "Submit failed",
        });
      }
    }
  };

  const handleReset = () => {
    setState({ stage: "camera", images: [] });
  };

  return (
    <div className="container">
      <header className="header">
        <h1>Journalizer</h1>
        <div
          className={`status ${serverStatus === "online" ? "success" : serverStatus === "offline" ? "error" : ""}`}
          style={{ marginTop: 8, justifyContent: "center" }}
        >
          <span className="status-dot" />
          {serverStatus === "checking" && "Connecting..."}
          {serverStatus === "online" && "Ready"}
          {serverStatus === "offline" && "Offline"}
        </div>
      </header>

      <main style={{ flex: 1, display: "flex", flexDirection: "column" }}>
        {state.stage === "camera" && (
          <Camera
            onCapture={handleCapture}
            onDone={handleDone}
            disabled={serverStatus !== "online"}
            pageCount={state.images.length}
          />
        )}

        {state.stage === "submitting" && (
          <div className="loading">
            <div className="spinner" />
            <p>Submitting...</p>
            <p style={{ fontSize: 14, color: "var(--text-secondary)" }}>
              {state.imageCount} page{state.imageCount !== 1 ? "s" : ""}
            </p>
          </div>
        )}

        {state.stage === "done" && (
          <div className="card" style={{ textAlign: "center" }}>
            <div style={{ fontSize: 48, marginBottom: 16 }}>&#10003;</div>
            <h2 style={{ marginBottom: 8 }}>Submitted!</h2>
            <p style={{ color: "var(--text-secondary)", marginBottom: 24 }}>
              {state.imageCount} page{state.imageCount !== 1 ? "s" : ""} queued for processing
            </p>
            <p style={{ fontSize: 14, color: "var(--text-secondary)", marginBottom: 24 }}>
              Entries will appear in Obsidian shortly.
            </p>

            <button onClick={handleReset}>
              Capture More
            </button>
          </div>
        )}

        {state.stage === "error" && (
          <div className="card" style={{ textAlign: "center" }}>
            <div style={{ fontSize: 48, marginBottom: 16, color: "var(--error)" }}>!</div>
            <h2 style={{ marginBottom: 8 }}>Error</h2>
            <p style={{ color: "var(--text-secondary)", marginBottom: 24 }}>
              {state.message}
            </p>
            <button onClick={handleReset}>Try Again</button>
          </div>
        )}
      </main>
    </div>
  );
}
