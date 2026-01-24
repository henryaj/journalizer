interface PreviewProps {
  images: string[];
  onAddMore: () => void;
  onRemove: (index: number) => void;
  onSubmit: () => void;
  onCancel: () => void;
}

export default function Preview({
  images,
  onAddMore,
  onRemove,
  onSubmit,
  onCancel,
}: PreviewProps) {
  return (
    <div>
      <div className="card">
        <h3 style={{ marginBottom: 16 }}>
          {images.length} page{images.length !== 1 ? "s" : ""} captured
        </h3>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(100px, 1fr))",
            gap: 12,
            marginBottom: 20,
          }}
        >
          {images.map((img, index) => (
            <div
              key={index}
              style={{
                position: "relative",
                aspectRatio: "3/4",
                borderRadius: 8,
                overflow: "hidden",
              }}
            >
              <img
                src={img}
                alt={`Page ${index + 1}`}
                style={{
                  width: "100%",
                  height: "100%",
                  objectFit: "cover",
                }}
              />
              <button
                onClick={() => onRemove(index)}
                style={{
                  position: "absolute",
                  top: 4,
                  right: 4,
                  width: 28,
                  height: 28,
                  padding: 0,
                  borderRadius: "50%",
                  background: "rgba(0,0,0,0.7)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  fontSize: 18,
                }}
                title="Remove"
              >
                &times;
              </button>
              <div
                style={{
                  position: "absolute",
                  bottom: 4,
                  left: 4,
                  background: "rgba(0,0,0,0.7)",
                  borderRadius: 4,
                  padding: "2px 8px",
                  fontSize: 12,
                }}
              >
                {index + 1}
              </div>
            </div>
          ))}

          {/* Add more button */}
          <button
            onClick={onAddMore}
            className="secondary"
            style={{
              aspectRatio: "3/4",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              gap: 8,
              padding: 12,
            }}
          >
            <span style={{ fontSize: 32 }}>+</span>
            <span style={{ fontSize: 12 }}>Add page</span>
          </button>
        </div>

        <p style={{ color: "var(--text-secondary)", fontSize: 14, marginBottom: 20 }}>
          Add all pages of your journal entry before transcribing.
        </p>
      </div>

      <div style={{ display: "flex", gap: 12, marginTop: 20 }}>
        <button className="secondary" onClick={onCancel} style={{ flex: 1 }}>
          Cancel
        </button>
        <button onClick={onSubmit} style={{ flex: 2 }}>
          Transcribe
        </button>
      </div>
    </div>
  );
}
