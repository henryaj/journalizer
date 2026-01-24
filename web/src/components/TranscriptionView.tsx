import type { TranscriptionResult } from "../lib/api";

interface TranscriptionViewProps {
  transcription: TranscriptionResult;
  date: string;
  onSave: () => void;
  onCancel: () => void;
}

export default function TranscriptionView({
  transcription,
  date,
  onSave,
  onCancel,
}: TranscriptionViewProps) {
  // Format date for display
  const displayDate = new Date(date).toLocaleDateString("en-US", {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  return (
    <div>
      <div className="card">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            marginBottom: 16,
          }}
        >
          <h3>Transcription Preview</h3>
          <span
            style={{
              fontSize: 12,
              background: "var(--bg-secondary)",
              padding: "4px 8px",
              borderRadius: 4,
            }}
          >
            {displayDate}
          </span>
        </div>

        {transcription.tags.length > 0 && (
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
            {transcription.tags.map((tag) => (
              <span
                key={tag}
                style={{
                  background: "var(--accent)",
                  padding: "4px 12px",
                  borderRadius: 16,
                  fontSize: 12,
                }}
              >
                #{tag}
              </span>
            ))}
          </div>
        )}

        <div
          style={{
            background: "var(--bg-secondary)",
            borderRadius: 8,
            padding: 16,
            maxHeight: 400,
            overflow: "auto",
            whiteSpace: "pre-wrap",
            lineHeight: 1.6,
          }}
        >
          {transcription.text}
        </div>
      </div>

      <div style={{ display: "flex", gap: 12, marginTop: 20 }}>
        <button className="secondary" onClick={onCancel} style={{ flex: 1 }}>
          Cancel
        </button>
        <button onClick={onSave} style={{ flex: 2 }}>
          Save to Obsidian
        </button>
      </div>
    </div>
  );
}
