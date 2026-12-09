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
  layoutMode?: string;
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
  layoutMode = "classic_white_bar",
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();

  // v7 Safe Dynamic Typography: prevents top-line clipping on YouTube Shorts thumbnails & mobile UI
  const cleanHeader = (headerText || "").trim();
  const dynamicFontSize = cleanHeader.length > 74 ? 42 : cleanHeader.length > 56 ? 46 : 50;

  // Phase 2: Subtle 3-second visual punch-in bump + smooth cinematic zoom
  const punchFrame = Math.min(durationInFrames - 1, Math.round(fps * 3.0));
  const punchBump = interpolate(frame, [punchFrame - 6, punchFrame, punchFrame + 14], [0, 0.032, 0.018], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const baseScale = interpolate(frame, [0, durationInFrames], [1.0, 1.11]);
  const scale = baseScale + punchBump;
  const panY = interpolate(frame, [0, durationInFrames], [0, -18]);
  const glow = 0.88 + 0.12 * Math.sin(frame * 0.08);
  const textFade = interpolate(frame, [0, 12], [0.85, 1.0], { extrapolateRight: "clamp" });

  // Layout 2: Full-bleed Cinematic Dark Frame with Frosted Glass Quote Card
  if (layoutMode === "cinema_dark_frame") {
    return (
      <AbsoluteFill style={{ backgroundColor: "#06080E" }}>
        {audioUrl ? <Audio src={staticFile(audioUrl)} /> : null}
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
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: "linear-gradient(to bottom, rgba(5,7,14,0.72) 0%, rgba(5,7,14,0.18) 45%, rgba(5,7,14,0.74) 100%)",
          }}
        />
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
                backgroundColor: "rgba(180, 235, 255, 0.85)",
                boxShadow: "0 0 12px rgba(130, 215, 255, 0.8)",
                transform: `translateY(${-dy}px)`,
                opacity: op,
              }}
            />
          );
        })}
        <div
          style={{
            position: "absolute",
            top: 260,
            left: 64,
            right: 64,
            backgroundColor: "rgba(10, 14, 24, 0.80)",
            border: "2px solid rgba(255, 255, 255, 0.20)",
            borderRadius: 28,
            padding: "40px 44px",
            opacity: textFade,
            boxShadow: "0 18px 48px rgba(0,0,0,0.55)",
          }}
        >
          <div
            style={{
              fontFamily: "DejaVu Sans, 'Noto Color Emoji', Arial, sans-serif",
              fontWeight: 800,
              fontSize: dynamicFontSize,
              lineHeight: 1.28,
              color: "#F8FAFC",
              textAlign: "center",
              wordBreak: "break-word",
            }}
          >
            {cleanHeader}
          </div>
        </div>
        <div
          style={{
            position: "absolute",
            bottom: 92,
            left: 0,
            right: 0,
            textAlign: "center",
            fontFamily: "DejaVu Sans, Arial, sans-serif",
            fontSize: 30,
            fontWeight: 600,
            color: "rgba(255,255,255,0.62)",
            letterSpacing: 1.4,
          }}
        >
          {brandTag || "@MidnightPOV"}
        </div>
      </AbsoluteFill>
    );
  }

  // Layout 3: Midnight-Indigo Split Reveal Card with Safe Top Zone + Glowing Amber Accent
  if (layoutMode === "split_reveal_card") {
    return (
      <AbsoluteFill style={{ backgroundColor: "#0B0D17", flexDirection: "column" }}>
        {audioUrl ? <Audio src={staticFile(audioUrl)} /> : null}
        <div
          style={{
            height: 510,
            width: "100%",
            background: "linear-gradient(180deg, #0D1224 0%, #151C36 100%)",
            borderBottom: "4px solid #F5B841",
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
            padding: "136px 72px 44px 72px",
            boxSizing: "border-box",
            overflow: "hidden",
            zIndex: 10,
            opacity: textFade,
          }}
        >
          <div
            style={{
              fontFamily: "DejaVu Sans, 'Noto Color Emoji', Arial, sans-serif",
              fontWeight: 900,
              fontSize: dynamicFontSize,
              lineHeight: 1.26,
              color: "#FFFDF7",
              textAlign: "center",
              wordBreak: "break-word",
            }}
          >
            {cleanHeader}
          </div>
        </div>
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
          {PARTICLES.map((p, i) => {
            const dy = ((frame * p.sp) % 140) - 70;
            const op = (0.3 + 0.25 * Math.sin(frame * 0.09 + i)) * glow;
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
                  backgroundColor: "rgba(255, 220, 140, 0.9)",
                  boxShadow: "0 0 12px rgba(255, 200, 100, 0.85)",
                  transform: `translateY(${-dy}px)`,
                  opacity: op,
                }}
              />
            );
          })}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: "linear-gradient(to bottom, rgba(0,0,0,0.22) 0%, rgba(0,0,0,0.04) 50%, rgba(0,0,0,0.64) 100%)",
            }}
          />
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
              color: "rgba(255,255,255,0.6)",
              letterSpacing: 1.4,
            }}
          >
            {brandTag || "@MidnightPOV"}
          </div>
        </div>
      </AbsoluteFill>
    );
  }

  // Layout 1 (Classic Proven Winner): Crisp Safe-Zone Top White Bar + Full-Bleed Visual
  return (
    <AbsoluteFill style={{ backgroundColor: "#0B0C10", flexDirection: "column" }}>
      {audioUrl ? <Audio src={staticFile(audioUrl)} /> : null}
      <div
        style={{
          height: 500,
          width: "100%",
          backgroundColor: "#FFFFFF",
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          padding: "132px 72px 44px 72px",
          boxSizing: "border-box",
          overflow: "hidden",
          zIndex: 10,
          opacity: textFade,
        }}
      >
        <div
          style={{
            fontFamily: "DejaVu Sans, 'Noto Color Emoji', Arial, sans-serif",
            fontWeight: 900,
            fontSize: dynamicFontSize,
            lineHeight: 1.25,
            color: "#111111",
            textAlign: "center",
            wordBreak: "break-word",
          }}
        >
          {cleanHeader}
        </div>
      </div>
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
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: "linear-gradient(to bottom, rgba(0,0,0,0.18) 0%, rgba(0,0,0,0.04) 50%, rgba(0,0,0,0.62) 100%)",
          }}
        />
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
