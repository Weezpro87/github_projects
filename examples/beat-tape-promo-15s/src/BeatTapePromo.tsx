import { Audio } from "@remotion/media";
import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import { AbsoluteFill, interpolate, staticFile, useVideoConfig } from "remotion";
import { Intro, OutNow, TitleCard, Tracklist } from "./scenes";
import { COLORS } from "./theme";
import { Visualizer } from "./Visualizer";

// Swap this file for your own track from Logic (public/beat.wav or .mp3).
const BEAT_SRC = "beat.wav";

const sceneStyle = {
  justifyContent: "center",
  alignItems: "center",
  flexDirection: "column",
  paddingBottom: 380, // keep text clear of the spectrum bars
} as const;

export const BeatTapePromo: React.FC = () => {
  const { fps, durationInFrames } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 40%, ${COLORS.purple}, ${COLORS.night} 75%)` }}>
      <Visualizer src={BEAT_SRC} />
      <TransitionSeries name="Scenes">
        <TransitionSeries.Sequence name="Intro" durationInFrames={3 * fps}>
          <Intro name="Intro" artist="WEEZ" kicker="PRESENTS" style={sceneStyle} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={wipe({ direction: "from-left" })} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence name="Title" durationInFrames={4 * fps}>
          <TitleCard name="Title" title="BEAT TAPE" volume="VOL. 1" style={sceneStyle} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={slide({ direction: "from-bottom" })} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence name="Tracklist" durationInFrames={4.5 * fps}>
          <Tracklist name="Tracklist" track1="Track 1" track2="Track 2" track3="Track 3" track4="Track 4" style={sceneStyle} />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence name="Out now" durationInFrames={3.5 * fps + 30}>
          <OutNow name="Out now" headline="OUT NOW" platforms="STREAM EVERYWHERE" handle="@weez" style={sceneStyle} />
        </TransitionSeries.Sequence>
      </TransitionSeries>
      <Audio
        name="Beat"
        src={staticFile(BEAT_SRC)}
        volume={(f) => interpolate(f, [durationInFrames - fps, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}
      />
    </AbsoluteFill>
  );
};
