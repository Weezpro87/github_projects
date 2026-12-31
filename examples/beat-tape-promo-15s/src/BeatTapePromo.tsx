import { Audio } from "@remotion/media";
import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import {
  AbsoluteFill,
  interpolate,
  staticFile,
  useVideoConfig,
} from "remotion";
import { Intro, OutNow, TitleCard, Tracklist } from "./scenes";
import { COLORS } from "./theme";
import { Backdrop } from "./Backdrop";
import { Visualizer } from "./Visualizer";

// Swap this file for your own track from Logic (public/beat.wav or .mp3).
const BEAT_SRC = "beat.wav";
// Weez's painting, used as the moving background.
const PAINTING_SRC = "painting.jpg";

export const BeatTapePromo: React.FC = () => {
  const { fps, durationInFrames, height } = useVideoConfig();
  // The scenes were laid out for the 1920-tall vertical cut. On shorter
  // frames (the square feed cut) shrink the type a little less than the frame
  // so it stays bold.
  const textScale = Math.min(1, (height / 1920) * 1.3);
  const sceneStyle = {
    justifyContent: "center",
    alignItems: "center",
    flexDirection: "column",
    paddingBottom: Math.round(380 * (height / 1920)), // keep text clear of the spectrum bars
    scale: textScale,
  } as const;
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 40%, ${COLORS.purple}, ${COLORS.night} 75%)`,
      }}
    >
      <Backdrop painting={PAINTING_SRC} audio={BEAT_SRC} />
      <Visualizer src={BEAT_SRC} />
      <TransitionSeries name="Scenes">
        <TransitionSeries.Sequence name="Intro" durationInFrames={3 * fps}>
          <Intro
            name="Intro"
            artist="WEEZ"
            kicker="POP BEATS PRESENTS"
            style={sceneStyle}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition
          presentation={wipe({ direction: "from-left" })}
          timing={linearTiming({ durationInFrames: 10 })}
        />
        <TransitionSeries.Sequence name="Title" durationInFrames={4 * fps}>
          <TitleCard
            name="Title"
            title="WEEZ BEAT TAPES"
            volume=""
            style={sceneStyle}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition
          presentation={slide({ direction: "from-bottom" })}
          timing={linearTiming({ durationInFrames: 10 })}
        />
        <TransitionSeries.Sequence
          name="Tracklist"
          durationInFrames={4.5 * fps}
        >
          <Tracklist
            name="Tracklist"
            track1="Homebuilt"
            track2="Douser"
            track3="Cram"
            track4="Ounces"
            style={sceneStyle}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition
          presentation={fade()}
          timing={linearTiming({ durationInFrames: 10 })}
        />
        <TransitionSeries.Sequence
          name="Out now"
          durationInFrames={3.5 * fps + 30}
        >
          <OutNow
            name="Out now"
            headline="OUT NOW"
            platforms="STREAM EVERYWHERE"
            handle="Weezpop.com"
            style={sceneStyle}
          />
        </TransitionSeries.Sequence>
      </TransitionSeries>
      <Audio
        name="Beat"
        src={staticFile(BEAT_SRC)}
        volume={(f) =>
          interpolate(f, [durationInFrames - fps, durationInFrames], [1, 0], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          })
        }
      />
    </AbsoluteFill>
  );
};
