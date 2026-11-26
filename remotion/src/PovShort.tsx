import React from "react";
import { AbsoluteFill, Audio, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface PovProps {
  durationSec: number;
  splitSec: number;
  audioUrl: string;
  headerText: string;
  line1: string;
  line2: string;
  img1: string;
  img2: string;
  atmosphere: string;
  brandTag: string;
}

export const PovShort: React.FC<PovProps> = ({
  durationSec,
  splitSec,
  audioUrl,
  headerText,
  line1,
  line2,
  img1,
  img2,
  brandTag,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const sec = frame / fps;

  const isSecond = sec >= splitSec;
  const activeImg = isSecond && img2 ? img2 : img1;
  const activeLine = isSecond ? line2 : line1;

  const scale = interpolate(frame, [0, durationInFrames], [1.0, 1.12]);
  const fadeCross = Math.abs(sec - splitSec) < 0.25 ? interpolate(Math.abs(sec - splitSec), [0, 0.25], [0.75, 1.0]) : 1.0;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0B0C10", flexDirection: "column" }}>
      {audioUrl ? <Audio src={staticFile(audioUrl)} /> : null}

      {/* Top Crisp White Header Bar (exact @conzo_4u scroll-stopper layout!) */}
      <div
        style={{
          height: 430,
          width: "100%",
          backgroundColor: "#FFFFFF",
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          padding: "70px 64px 36px 64px",
          boxSizing: "border-box",
          zIndex: 10,
        }}
      >
        <div
          style={{
            fontFamily: "DejaVu Sans, 'Noto Color Emoji', Arial, sans-serif",
            fontWeight: 900,
            fontSize: 54,
            lineHeight: 1.24,
            color: "#111111",
            textAlign: "center",
          }}
        >
          {headerText}
        </div>
      </div>

      {/* Bottom 78% Moody Drifting Anime-Cinema Visual */}
      <div style={{ flex: 1, position: "relative", overflow: "hidden", backgroundColor: "#0B0C10" }}>
        {activeImg ? (
          <Img
            src={staticFile(activeImg)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${scale})`,
              opacity: fadeCross,
            }}
          />
        ) : null}

        {/* Cinematic dark gradient vignette */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: "linear-gradient(to bottom, rgba(0,0,0,0.22) 0%, rgba(0,0,0,0.05) 45%, rgba(0,0,0,0.78) 100%)",
          }}
        />

        {/* Subtle poetic subtitle */}
        <div
          style={{
            position: "absolute",
            left: 64,
            right: 64,
            bottom: 220,
            textAlign: "center",
          }}
        >
          <span
            style={{
              fontFamily: "DejaVu Sans, 'Noto Color Emoji', Arial, sans-serif",
              fontSize: 44,
              fontWeight: 700,
              lineHeight: 1.32,
              color: "#F8F9FA",
              textShadow: "0 4px 18px rgba(0,0,0,0.95)",
            }}
          >
            {activeLine}
          </span>
        </div>

        {/* Clean subtle @Handle watermark */}
        <div
          style={{
            position: "absolute",
            bottom: 95,
            left: 0,
            right: 0,
            textAlign: "center",
            fontFamily: "DejaVu Sans, Arial, sans-serif",
            fontSize: 30,
            fontWeight: 600,
            color: "rgba(255,255,255,0.62)",
            letterSpacing: 1.2,
          }}
        >
          {brandTag || "@MidnightPOV"}
        </div>
      </div>
    </AbsoluteFill>
  );
};
