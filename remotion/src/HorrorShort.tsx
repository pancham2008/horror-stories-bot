import React from "react";
import { AbsoluteFill, Audio, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface SceneItem {
  img: string;
  caption: string;
  start: number;
  end: number;
}

export interface CaptionChunk {
  text: string;
  start: number;
  end: number;
  isTwist?: boolean;
}

export interface HorrorProps {
  durationSec: number;
  twistStartSec: number;
  audioUrl: string;
  hookText: string;
  twistLine: string;
  brandTag: string;
  scenes: SceneItem[];
  captions?: CaptionChunk[];
}

export const HorrorShort: React.FC<HorrorProps> = ({
  durationSec,
  twistStartSec,
  audioUrl,
  hookText,
  twistLine,
  brandTag,
  scenes,
  captions = [],
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const punchFrame = Math.round(fps * 3.0);
  const punchBump = interpolate(frame, [punchFrame - 5, punchFrame, punchFrame + 12], [0, 0.04, 0.0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const t = frame / fps;

  const isTwist = t >= twistStartSec;

  // Zero-flash scene resolver: always holds the latest started scene (NEVER flashes the final scene on pauses!)
  let activeIdx = 0;
  for (let i = 0; i < scenes.length; i++) {
    if (t >= scenes[i].start) {
      activeIdx = i;
    }
  }
  const active = scenes[activeIdx] || { img: "art/scene_1.jpg", caption: hookText, start: 0, end: durationSec };

  const localDur = Math.max(1, active.end - active.start);
  const elapsed = Math.max(0, t - active.start);
  const progress = Math.min(1, elapsed / localDur);

  // Smooth alternating Ken Burns zoom + subtle dark cinema dip on scene cuts
  const scale = activeIdx % 2 === 0 ? interpolate(progress, [0, 1], [1.03, 1.14]) : interpolate(progress, [0, 1], [1.14, 1.03]);
  const cutDip = activeIdx > 0 && elapsed < 0.28 ? interpolate(elapsed, [0, 0.28], [0.22, 1.0]) : 1.0;
  const flicker = (isTwist ? 0.88 + 0.12 * Math.sin(frame * 1.4) : 0.96 + 0.04 * Math.sin(frame * 0.25)) * cutDip;

  // Live word-chunk caption lookup (synced to spoken audio)
  let currentCaption = isTwist ? twistLine : hookText;
  let captionElapsed = 0.2;
  if (captions.length > 0) {
    let cIdx = 0;
    for (let i = 0; i < captions.length; i++) {
      if (t >= captions[i].start) cIdx = i;
    }
    const c = captions[cIdx];
    if (c) {
      currentCaption = c.text;
      captionElapsed = Math.max(0, t - c.start);
    }
  }
  const popScale = interpolate(Math.min(0.14, captionElapsed), [0, 0.14], [0.94, 1.0]);

  return (
    <AbsoluteFill style={{ backgroundColor: "#040204", fontFamily: "DejaVu Sans, sans-serif", overflow: "hidden" }}>
      <Audio src={staticFile(audioUrl)} />
      <AbsoluteFill style={{ opacity: flicker }}>
        <Img
          src={staticFile(active.img)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${scale + punchBump})`,
            filter: isTwist ? "contrast(1.24) saturate(0.72) brightness(0.76)" : "contrast(1.12) saturate(0.85) brightness(0.84)",
          }}
        />
      </AbsoluteFill>

      {/* Moody Crimson-Black Vignette */}
      <AbsoluteFill
        style={{
          background: isTwist
            ? "radial-gradient(circle, rgba(28,0,5,0.16) 24%, rgba(0,0,0,0.92) 100%)"
            : "radial-gradient(circle, rgba(0,0,0,0.10) 35%, rgba(0,0,0,0.86) 100%)",
        }}
      />

      {/* Top Subtle Brand Badge */}
      <div
        style={{
          position: "absolute",
          top: 96,
          width: "100%",
          textAlign: "center",
          letterSpacing: 6,
          fontSize: 26,
          fontWeight: 700,
          color: "rgba(225, 45, 55, 0.88)",
          textTransform: "uppercase",
          textShadow: "0 2px 14px rgba(0,0,0,0.95)",
        }}
      >
        {brandTag}
      </div>

      {/* Live Spoken Word-Synced Horror Captions */}
      <div
        style={{
          position: "absolute",
          bottom: 340,
          left: 56,
          right: 56,
          textAlign: "center",
          transform: `scale(${popScale})`,
          padding: "22px 28px",
          borderRadius: 18,
          backgroundColor: isTwist ? "rgba(105, 8, 16, 0.78)" : "rgba(6, 5, 9, 0.72)",
          border: isTwist ? "2px solid rgba(255, 72, 82, 0.75)" : "1px solid rgba(255,255,255,0.16)",
          boxShadow: "0 14px 40px rgba(0,0,0,0.80)",
        }}
      >
        <div
          style={{
            color: isTwist ? "#FFE8EA" : "#FFFFFF",
            fontSize: isTwist ? 54 : 52,
            fontWeight: 900,
            lineHeight: 1.22,
            textShadow: "0 4px 18px rgba(0,0,0,0.95)",
          }}
        >
          {currentCaption}
        </div>
      </div>

      {/* Bottom Progress Bar */}
      <div style={{ position: "absolute", bottom: 0, left: 0, height: 8, width: `${Math.min(100, (t / Math.max(1, durationSec)) * 100)}%`, backgroundColor: "#D11D27" }} />
    </AbsoluteFill>
  );
};
