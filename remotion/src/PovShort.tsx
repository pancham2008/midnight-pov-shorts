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

const PARTICLES = [
  { x: 14, y: 22, s: 5, sp: 0.7 },
  { x: 32, y: 58, s: 4, sp: 0.5 },
  { x: 54, y: 34, s: 6, sp: 0.8 },
  { x: 76, y: 66, s: 4, sp: 0.6 },
  { x: 88, y: 28, s: 5, sp: 0.9 },
  { x: 24, y: 80, s: 5, sp: 0.55 },
  { x: 64, y: 78, s: 4, sp: 0.75 },
];

export const PovShort: React.FC<PovProps> = ({
  audioUrl,
  headerText,
  img1,
  brandTag,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const scale = interpolate(frame, [0, durationInFrames], [1.0, 1.11]);
  const panY = interpolate(frame, [0, durationInFrames], [0, -18]);
  const glow = 0.88 + 0.12 * Math.sin(frame * 0.08);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0B0C10", flexDirection: "column" }}>
      {audioUrl ? <Audio src={staticFile(audioUrl)} /> : null}

      {/* Top Crisp White Header Bar — 1 Deep Relatable Quote */}
      <div
        style={{
          height: 450,
          width: "100%",
          backgroundColor: "#FFFFFF",
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          padding: "76px 68px 40px 68px",
          boxSizing: "border-box",
          zIndex: 10,
        }}
      >
        <div
          style={{
            fontFamily: "DejaVu Sans, 'Noto Color Emoji', Arial, sans-serif",
            fontWeight: 900,
            fontSize: 56,
            lineHeight: 1.25,
            color: "#111111",
            textAlign: "center",
          }}
        >
          {headerText}
        </div>
      </div>

      {/* Bottom Full-Bleed Single Matching Anime-Cinema Visual with Smooth Motion */}
      <div style={{ flex: 1, position: "relative", overflow: "hidden", backgroundColor: "#0B0C10" }}>
        {img1 ? (
          <Img
            src={staticFile(img1)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${scale}) translateY(${panY}px)`,
            }}
          />
        ) : null}

        {/* Subtle drifting ambient light motes (keeps visual alive & monetization-safe) */}
        {PARTICLES.map((p, i) => {
          const dy = ((frame * p.sp) % 140) - 70;
          const op = (0.28 + 0.25 * Math.sin(frame * 0.09 + i)) * glow;
          return (
            <div
              key={i}
              style={{
                position: "absolute",
                left: `${p.x}%`,
                top: `${p.y}%`,
                width: p.s,
                height: p.s,
                borderRadius: "50%",
                backgroundColor: "rgba(255, 240, 210, 0.85)",
                boxShadow: "0 0 12px rgba(255, 230, 180, 0.8)",
                transform: `translateY(${-dy}px)`,
                opacity: op,
              }}
            />
          );
        })}

        {/* Cinematic soft dark vignette */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: "linear-gradient(to bottom, rgba(0,0,0,0.18) 0%, rgba(0,0,0,0.04) 50%, rgba(0,0,0,0.62) 100%)",
          }}
        />

        {/* Subtle clean @Handle watermark */}
        <div
          style={{
            position: "absolute",
            bottom: 90,
            left: 0,
            right: 0,
            textAlign: "center",
            fontFamily: "DejaVu Sans, Arial, sans-serif",
            fontSize: 30,
            fontWeight: 600,
            color: "rgba(255,255,255,0.58)",
            letterSpacing: 1.4,
          }}
        >
          {brandTag || "@MidnightPOV"}
        </div>
      </div>
    </AbsoluteFill>
  );
};
