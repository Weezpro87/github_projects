import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, POSTER_FONT } from "./theme";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// One caption line: on screen from `from` to `to` (seconds).
// Wrap a word in *stars* to paint it gold.
export type CaptionLine = { readonly from: number; readonly to: number; readonly text: string };

// Burned-in captions for sound-off viewers, TikTok style: each word pops in
// on its own, the line sits on a dark sticker so it reads over the painting.
// `top` is the line's distance from the top of the frame, chosen per format
// so it stays clear of the Reels / Stories buttons.
export const Captions: React.FC<{ readonly lines: readonly CaptionLine[]; readonly top: number }> = ({ lines, top }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const line = lines.find((l) => t >= l.from && t < l.to);
  if (!line) {
    return null;
  }

  const local = frame - line.from * fps;
  // A *starred phrase* can span several words: track it word by word.
  let inGold = false;
  const words = line.text.split(" ").map((raw) => {
    const opens = raw.startsWith("*");
    const closes = raw.endsWith("*") && (raw.length > 1 || !opens);
    const gold = inGold || opens;
    inGold = (inGold || opens) && !closes;
    return { word: raw.replace(/\*/g, ""), gold };
  });
  const perWord = Math.min(5, (0.6 * fps) / words.length + 2); // frames between words
  const fadeOut = interpolate(frame, [line.to * fps - 5, line.to * fps], [1, 0], clamp);

  return (
    <AbsoluteFill style={{ alignItems: "center", pointerEvents: "none" }}>
      <div
        style={{
          position: "absolute",
          top,
          maxWidth: 860,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "4px 18px",
          padding: "16px 34px 20px",
          borderRadius: 22,
          background: "rgba(5, 6, 15, 0.72)",
          boxShadow: `0 0 0 4px ${COLORS.pink}55`,
          opacity: fadeOut * interpolate(local, [0, 4], [0, 1], clamp),
        }}
      >
        {words.map(({ word, gold }, i) => {
          const start = i * perWord;
          return (
            <span
              key={i}
              style={{
                fontFamily: POSTER_FONT,
                fontSize: 66,
                lineHeight: 1.15,
                letterSpacing: 2,
                textTransform: "uppercase",
                color: gold ? COLORS.yellow : COLORS.white,
                opacity: interpolate(local, [start, start + 3], [0, 1], clamp),
                scale: interpolate(local, [start, start + 0.25 * fps], [1.35, 1], {
                  ...clamp,
                  easing: Easing.spring({ damping: 12 }),
                  output: "perceptual-scale",
                }),
              }}
            >
              {word}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
