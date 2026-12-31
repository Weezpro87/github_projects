import { useWindowedAudioData, visualizeAudio } from "@remotion/media-utils";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

// Weez's painting behind the whole promo: a slow camera drift across it,
// with the gold veins lifting on every kick of the beat.
export const Backdrop: React.FC<{
  readonly painting: string;
  readonly audio: string;
}> = ({ painting, audio }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const { audioData, dataOffsetInSeconds } = useWindowedAudioData({
    src: staticFile(audio),
    frame,
    fps,
    windowInSeconds: 30,
  });
  const bass = audioData
    ? visualizeAudio({
        fps,
        frame,
        audioData,
        numberOfSamples: 64,
        optimizeFor: "speed",
        dataOffsetInSeconds,
      })
        .slice(0, 4)
        .reduce((a, b) => a + b, 0) / 4
    : 0;
  const lift = Math.min(1, bass * 2.5);

  const drift = {
    // The painting is landscape and the video is vertical, so drift sideways
    // along the gold veins while slowly pushing in.
    translate: interpolate(frame, [0, durationInFrames], ["-6% 0%", "6% -2%"], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.bezier(0.45, 0, 0.55, 1),
    }),
    scale: interpolate(frame, [0, durationInFrames], [1.15, 1.3], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }),
  } as const;

  const imgStyle = {
    width: "100%",
    height: "100%",
    objectFit: "cover",
  } as const;

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#05060f" }}>
      <AbsoluteFill style={drift}>
        <Img src={staticFile(painting)} style={imgStyle} />
        {/* gold lift: a brightened copy screened on top, stronger on the kick */}
        <Img
          src={staticFile(painting)}
          style={{
            ...imgStyle,
            position: "absolute",
            inset: 0,
            mixBlendMode: "screen",
            filter: "saturate(1.5) brightness(1.3) contrast(1.4)",
            opacity: lift * 0.55,
          }}
        />
      </AbsoluteFill>
      {/* darken top and bottom so the text and bars read */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(to bottom, rgba(5,6,15,0.55) 0%, rgba(5,6,15,0.25) 35%, rgba(5,6,15,0.35) 60%, rgba(5,6,15,0.85) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
