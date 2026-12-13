import { Composition } from "remotion";
import { BeatTapePromo } from "./BeatTapePromo";
import { REEL_CAPTIONS, SOCIAL_LAYOUT, STORY_CAPTIONS } from "./social";

// 15 s vertical promo for Reels / TikTok / Shorts.
// Scene lengths: 3 + 4 + 4.5 + 4.5 s, minus three 10-frame transitions = 450 frames.
const video = { durationInFrames: 450, fps: 30, width: 1080, height: 1920 } as const;

export const MyComposition = () => {
  return (
    <>
      {/* The original promo, no captions. */}
      <Composition id="BeatTapePromo15s" component={BeatTapePromo} {...video} />
      {/* Instagram Reel: captions, laid out clear of the Reels buttons. */}
      <Composition
        id="BeatTapeReel15s"
        component={BeatTapePromo}
        {...video}
        defaultProps={{ captions: REEL_CAPTIONS, ...SOCIAL_LAYOUT }}
      />
      {/* Instagram Story: same cut, the call to action asks for a reply. */}
      <Composition
        id="BeatTapeStory15s"
        component={BeatTapePromo}
        {...video}
        defaultProps={{ captions: STORY_CAPTIONS, ...SOCIAL_LAYOUT }}
      />
    </>
  );
};
