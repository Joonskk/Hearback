import { ImageResponse } from "next/og";

// The picture shown when someone shares the link on LinkedIn, Slack or iMessage.

export const alt = "Hearback: ask your job search anything";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        padding: 90,
        color: "white",
        background: "linear-gradient(135deg, #18225a, #4c63c4)",
      }}
    >
      <div style={{ fontSize: 40, opacity: 0.85 }}>Hearback</div>
      <div style={{ fontSize: 92, lineHeight: 1.05, marginTop: 24 }}>
        Ask your job search anything.
      </div>
      <div style={{ fontSize: 34, marginTop: 36, opacity: 0.85 }}>
        Your postings, notes and resumes, with answers that show their sources.
      </div>
    </div>,
    size,
  );
}
