import React from "react";
import { Composition } from "remotion";
import { HorrorShort, HorrorProps } from "./HorrorShort";

const defaultProps: HorrorProps = {
  durationSec: 42,
  twistStartSec: 36,
  audioUrl: "mixed_audio.mp3",
  hookText: "My smart doorbell sent an alert at 3:14 AM.",
  twistLine: "The camera showed someone walking out of my house.",
  brandTag: "@ThePancham",
  scenes: [{ img: "art/scene_1.jpg", caption: "3:14 AM alert.", start: 0, end: 42 }],
  captions: [{ text: "My smart doorbell sent", start: 0, end: 2.5, isTwist: false }],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="HorrorShort"
      component={HorrorShort}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={1260}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(300, Math.ceil((props.durationSec || 42) * 30)),
      })}
    />
  );
};
