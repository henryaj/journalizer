import { useState } from "react";
import type { TranscriptionResult } from "../lib/api";

interface DatePromptProps {
  transcription: TranscriptionResult;
  onConfirm: (date: string) => void;
  onCancel: () => void;
}

export default function DatePrompt({ transcription, onConfirm, onCancel }: DatePromptProps) {
  // Default to today
  const today = new Date().toISOString().split("T")[0];
  const [date, setDate] = useState(today);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (date) {
      onConfirm(date);
    }
  };

  return (
    <div>
      <div className="card">
        <h3 style={{ marginBottom: 16 }}>When was this entry written?</h3>
        <p style={{ color: "var(--text-secondary)", marginBottom: 20 }}>
          We couldn't detect a date in your journal entry. Please select the date.
        </p>

        <form onSubmit={handleSubmit}>
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            style={{
              marginBottom: 16,
              fontSize: 18,
              padding: 16,
            }}
          />

          {/* Quick date buttons */}
          <div style={{ display: "flex", gap: 8, marginBottom: 20, flexWrap: "wrap" }}>
            <button
              type="button"
              className="secondary"
              style={{ padding: "8px 16px", fontSize: 14 }}
              onClick={() => setDate(today)}
            >
              Today
            </button>
            <button
              type="button"
              className="secondary"
              style={{ padding: "8px 16px", fontSize: 14 }}
              onClick={() => {
                const yesterday = new Date();
                yesterday.setDate(yesterday.getDate() - 1);
                setDate(yesterday.toISOString().split("T")[0]);
              }}
            >
              Yesterday
            </button>
          </div>
        </form>

        {/* Preview snippet */}
        <div
          style={{
            background: "var(--bg-secondary)",
            borderRadius: 8,
            padding: 12,
            fontSize: 14,
            color: "var(--text-secondary)",
            maxHeight: 100,
            overflow: "hidden",
          }}
        >
          <em>Preview:</em> {transcription.text.slice(0, 200)}
          {transcription.text.length > 200 && "..."}
        </div>
      </div>

      <div style={{ display: "flex", gap: 12, marginTop: 20 }}>
        <button className="secondary" onClick={onCancel} style={{ flex: 1 }}>
          Cancel
        </button>
        <button onClick={() => onConfirm(date)} disabled={!date} style={{ flex: 2 }}>
          Continue
        </button>
      </div>
    </div>
  );
}
