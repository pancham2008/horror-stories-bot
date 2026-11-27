import React from "react";
import { Composition } from "remotion";
import { HorrorShort, HorrorProps } from "./HorrorShort";

const defaultProps: HorrorProps = {
  durationSec: 45,
  twistStartSec: 39,
  audioUrl: "mixed_audio.mp3",
  hookText: "Never look at your hallway mirror after 3 AM.",
  twistLine: "My reflection blinked two seconds before I did.",
  brandTag: "@ThePancham",
  scenes: [
    { img: "art/scene_1.jpg", caption: "The hallway went dead silent.", start: 0, end: 8 },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="HorrorShort"
      component={HorrorShort}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={1350}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(300, Math.ceil((props.durationSec || 45) * 30)),
      })}
    />
  );
};
