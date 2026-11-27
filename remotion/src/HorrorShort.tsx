import React from "react";
import { AbsoluteFill, Audio, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

export interface SceneItem {
  img: string;
  caption: string;
  start: number;
  end: number;
}

export interface HorrorProps {
  durationSec: number;
  twistStartSec: number;
  audioUrl: string;
  hookText: string;
  twistLine: string;
  brandTag: string;
  scenes: SceneItem[];
}

export const HorrorShort: React.FC<HorrorProps> = ({
  durationSec,
  twistStartSec,
  audioUrl,
  hookText,
  twistLine,
  brandTag,
  scenes,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const isTwist = t >= twistStartSec;
  let activeIdx = scenes.findIndex((s) => t >= s.start && t < s.end);
  if (activeIdx === -1) activeIdx = Math.max(0, scenes.length - 1);
  const active = scenes[activeIdx] || { img: "art/scene_1.jpg", caption: hookText, start: 0, end: durationSec };

  const localDur = Math.max(1, active.end - active.start);
  const progress = Math.min(1, Math.max(0, (t - active.start) / localDur));
  const scale = activeIdx % 2 === 0 ? interpolate(progress, [0, 1], [1.04, 1.15]) : interpolate(progress, [0, 1], [1.15, 1.04]);
  const flicker = isTwist ? 0.88 + 0.12 * Math.sin(frame * 1.4) : 0.96 + 0.04 * Math.sin(frame * 0.25);

  const displayCaption = isTwist ? twistLine : t < (scenes[0]?.start || 3.2) ? hookText : active.caption;

  return (
    <AbsoluteFill style={{ backgroundColor: "#050305", fontFamily: "DejaVu Sans, sans-serif", overflow: "hidden" }}>
      <Audio src={staticFile(audioUrl)} />
      <AbsoluteFill style={{ opacity: flicker }}>
        <Img
          src={staticFile(active.img)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${scale})`,
            filter: isTwist ? "contrast(1.22) saturate(0.75) brightness(0.78)" : "contrast(1.12) saturate(0.85) brightness(0.82)",
          }}
        />
      </AbsoluteFill>

      {/* Dark Crimson Vignette */}
      <AbsoluteFill
        style={{
          background: isTwist
            ? "radial-gradient(circle, rgba(25,0,4,0.18) 25%, rgba(0,0,0,0.92) 100%)"
            : "radial-gradient(circle, rgba(0,0,0,0.12) 35%, rgba(0,0,0,0.88) 100%)",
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
          color: "rgba(220, 45, 55, 0.88)",
          textTransform: "uppercase",
          textShadow: "0 2px 14px rgba(0,0,0,0.95)",
        }}
      >
        {brandTag}
      </div>

      {/* Center-Lower High-Contrast Horror Captions */}
      <div
        style={{
          position: "absolute",
          bottom: 330,
          left: 64,
          right: 64,
          textAlign: "center",
          padding: "24px 28px",
          borderRadius: 18,
          backgroundColor: isTwist ? "rgba(95, 8, 16, 0.72)" : "rgba(8, 6, 10, 0.68)",
          border: isTwist ? "2px solid rgba(255, 70, 80, 0.65)" : "1px solid rgba(255,255,255,0.16)",
          boxShadow: "0 14px 40px rgba(0,0,0,0.75)",
        }}
      >
        <div
          style={{
            color: isTwist ? "#FFE8EA" : "#F8F8FA",
            fontSize: isTwist ? 52 : 48,
            fontWeight: 800,
            lineHeight: 1.24,
            textShadow: "0 4px 16px rgba(0,0,0,0.95)",
          }}
        >
          {displayCaption}
        </div>
      </div>

      {/* Bottom Progress Bar */}
      <div style={{ position: "absolute", bottom: 0, left: 0, height: 8, width: `${Math.min(100, (t / Math.max(1, durationSec)) * 100)}%`, backgroundColor: "#C81D25" }} />
    </AbsoluteFill>
  );
};
