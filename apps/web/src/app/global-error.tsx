"use client";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="zh-CN">
      <body className="antialiased">
        <div style={{ maxWidth: 560, margin: "80px auto", padding: 24, fontFamily: "sans-serif" }}>
          <h1 style={{ fontSize: 24, marginBottom: 12 }}>应用发生错误</h1>
          <p style={{ color: "#666", marginBottom: 16 }}>{error.message || "请刷新后重试"}</p>
          <button
            type="button"
            onClick={() => reset()}
            style={{
              padding: "8px 16px",
              border: "1px solid #111",
              background: "#111",
              color: "#fff",
              cursor: "pointer",
            }}
          >
            重试
          </button>
        </div>
      </body>
    </html>
  );
}
