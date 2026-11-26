import React from "react";
import { Composition } from "remotion";
import { PovShort } from "./PovShort";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="PovShort"
    component={PovShort}
    durationInFrames={420}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={{
      durationSec: 13,
      splitSec: 6.5,
      audioUrl: "mixed_audio.mp3",
      headerText: "POV: you finally understand why old people go for quiet walks alone",
      line1: "One day you stop chasing noise.",
      line2: "And realize peace was the dream all along.",
      img1: "",
      img2: "",
      atmosphere: "rain",
      brandTag: "@MidnightPOV",
    }}
    calculateMetadata={({ props }) => ({
      durationInFrames: Math.max(240, Math.ceil((props.durationSec || 13) * 30)),
    })}
  />
);
