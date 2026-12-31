import { useWindowedAudioData, visualizeAudio } from "@remotion/media-utils";
import {
  AbsoluteFill,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { COLORS } from "./theme";

const BAR_COUNT = 24;

// Spectrum bars and a bass-reactive glow, driven by the actual audio file.
// Rendered once for the whole video, so it never jumps at scene cuts.
export const Visualizer: React.FC<{ readonly src: string }> = ({ src }) => {
  const frame = useCurrentFrame();
  const { fps, height } = useVideoConfig();
  // Bars were sized for the 1920-tall vertical cut; shrink them for shorter frames.
  const k = height / 1920;

  const { audioData, dataOffsetInSeconds } = useWindowedAudioData({
    src: staticFile(src),
    frame,
    fps,
    windowInSeconds: 30,
  });

  if (!audioData) {
    return null;
  }

  const raw = visualizeAudio({
    fps,
    frame,
    audioData,
    numberOfSamples: 64,
    optimizeFor: "speed",
    dataOffsetInSeconds,
  });

  // Square-root scaling keeps the hits punchy; higher bands get a boost
  // because bass naturally dominates the spectrum.
  const levels = raw
    .slice(0, BAR_COUNT)
    .map((v, i) => Math.min(1, Math.sqrt(v) * 1.4 * (1 + i / 6)));
  const bass = raw.slice(0, 4).reduce((a, b) => a + b, 0) / 4;
  const glow = Math.min(1, bass * 3);

  return (
    <AbsoluteFill>
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 42%, rgba(240,201,106,${0.05 + glow * 0.25}) 0%, transparent ${45 + glow * 20}%)`,
        }}
      />
      <AbsoluteFill
        style={{
          flexDirection: "row",
          alignItems: "flex-end",
          gap: 10,
          padding: `0 80px ${Math.round(140 * k)}px`,
        }}
      >
        {levels.map((v, i) => (
          <div
            key={i}
            style={{
              flex: 1,
              height: (24 + v * 420) * k,
              borderRadius: 8,
              background: `linear-gradient(to top, ${COLORS.pink}, ${i % 3 === 0 ? COLORS.cyan : COLORS.yellow})`,
              opacity: 0.85,
            }}
          />
        ))}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
