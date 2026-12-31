import { Composition } from "remotion";
import { BeatTapePromo } from "./BeatTapePromo";

// 15 s vertical promo for Reels / TikTok / Shorts.
// Scene lengths: 3 + 4 + 4.5 + 4.5 s, minus three 10-frame transitions = 450 frames.
export const MyComposition = () => {
  return (
    <>
      <Composition
        id="BeatTapePromo15s"
        component={BeatTapePromo}
        durationInFrames={450}
        fps={30}
        width={1080}
        height={1920}
      />
      {/* Same promo, square, for the Instagram feed and X. */}
      <Composition
        id="BeatTapePromo15sSquare"
        component={BeatTapePromo}
        durationInFrames={450}
        fps={30}
        width={1080}
        height={1080}
      />
    </>
  );
};
