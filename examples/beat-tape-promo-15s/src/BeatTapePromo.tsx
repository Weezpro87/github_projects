import { Audio } from "@remotion/media";
import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import { AbsoluteFill, interpolate, staticFile, useVideoConfig } from "remotion";
import { Intro, OutNow, TitleCard, Tracklist } from "./scenes";
import { COLORS } from "./theme";
import { Backdrop } from "./Backdrop";
import { Visualizer } from "./Visualizer";
import { Captions, type CaptionLine } from "./Captions";

// Swap this file for your own track from Logic (public/beat.wav or .mp3).
const BEAT_SRC = "beat.wav";
// Weez's painting, used as the moving background.
const PAINTING_SRC = "painting.jpg";

const baseSceneStyle = {
  justifyContent: "center",
  alignItems: "center",
  flexDirection: "column",
} as const;

// The social cuts (Reel, Story) pass captions and a safe-zone layout.
// With no props this renders the original promo unchanged.
export type PromoProps = {
  readonly captions?: readonly CaptionLine[];
  readonly captionTop?: number;
  readonly sceneShift?: number; // extra space under the scenes, to make room for captions
  readonly barsBottom?: number;
  readonly barsMaxHeight?: number;
};

export const BeatTapePromo: React.FC<PromoProps> = ({ captions, captionTop = 1100, sceneShift = 0, barsBottom, barsMaxHeight }) => {
  const { fps, durationInFrames } = useVideoConfig();
  // keep text clear of the spectrum bars (and captions, in the social cuts)
  const sceneStyle = { ...baseSceneStyle, paddingBottom: 380 + sceneShift };
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 40%, ${COLORS.purple}, ${COLORS.night} 75%)` }}>
      <Backdrop painting={PAINTING_SRC} audio={BEAT_SRC} />
      <Visualizer src={BEAT_SRC} bottom={barsBottom} maxHeight={barsMaxHeight} />
      <TransitionSeries name="Scenes">
        <TransitionSeries.Sequence name="Intro" durationInFrames={3 * fps}>
          <Intro name="Intro" artist="WEEZ" kicker="POP BEATS PRESENTS" style={sceneStyle} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence name="Title" durationInFrames={4 * fps}>
          <TitleCard name="Title" title="WEEZ BEAT TAPES" volume="" style={sceneStyle} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={slide({ direction: "from-bottom" })} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence name="Tracklist" durationInFrames={4.5 * fps}>
          <Tracklist name="Tracklist" track1="Homebuilt" track2="Douser" track3="Cram" track4="Ounces" style={sceneStyle} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence name="Out now" durationInFrames={3.5 * fps + 30}>
          <OutNow name="Out now" headline="OUT NOW" platforms="STREAM EVERYWHERE" handle="Weezpop.com" style={sceneStyle} />
        </TransitionSeries.Sequence>
      </TransitionSeries>
      {captions ? <Captions lines={captions} top={captionTop} /> : null}
      <Audio
        name="Beat"
        src={staticFile(BEAT_SRC)}
        volume={(f) => interpolate(f, [durationInFrames - fps, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
      />
    </AbsoluteFill>
  );
};
