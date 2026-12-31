import {
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { COLORS, POSTER_FONT, TAG_FONT } from "./theme";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// ---------- Scene 1: "WEEZ PRESENTS" — letters slam in one by one ----------

const IntroInner = ({
  artist,
  kicker,
}: {
  readonly artist: string;
  readonly kicker: string;
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      <div style={{ display: "flex" }}>
        {artist.split("").map((letter, i) => (
          <span
            key={i}
            style={{
              fontFamily: TAG_FONT,
              fontSize: 260,
              color: COLORS.yellow,
              textShadow: `10px 10px 0 ${COLORS.pink}, 20px 20px 0 ${COLORS.night}`,
              opacity: interpolate(frame, [i * 4, i * 4 + 4], [0, 1], clamp),
              scale: interpolate(frame, [i * 4, i * 4 + 0.4 * fps], [2.4, 1], {
                ...clamp,
                easing: Easing.spring({ damping: 14 }),
                output: "perceptual-scale",
              }),
              rotate: `${(i % 2 ? 1 : -1) * 6}deg`,
            }}
          >
            {letter}
          </span>
        ))}
      </div>
      <div
        style={{
          fontFamily: POSTER_FONT,
          fontSize: 72,
          letterSpacing: 18,
          color: COLORS.white,
          marginTop: 20,
          opacity: interpolate(frame, [0.8 * fps, 1.2 * fps], [0, 1], clamp),
          translate: interpolate(
            frame,
            [0.8 * fps, 1.2 * fps],
            ["0px 40px", "0px 0px"],
            {
              ...clamp,
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            },
          ),
        }}
      >
        {kicker}
      </div>
    </>
  );
};

export const Intro = Interactive.create({
  Component: IntroInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
    artist: { type: "string", default: "WEEZ", description: "Artist name" },
    kicker: {
      type: "string",
      default: "PRESENTS",
      description: "Line under the name",
    },
  },
});

// ---------- Scene 2: the tape title, stamped on with a drip ----------

const TitleInner = ({
  title,
  volume,
}: {
  readonly title: string;
  readonly volume: string;
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      <div
        style={{
          fontFamily: POSTER_FONT,
          fontSize: 120,
          letterSpacing: 10,
          color: COLORS.cyan,
          opacity: interpolate(frame, [0, 0.3 * fps], [0, 1], clamp),
        }}
      >
        THE NEW
      </div>
      <div
        style={{
          fontFamily: TAG_FONT,
          fontSize: 165,
          maxWidth: 920,
          lineHeight: 1,
          textAlign: "center",
          color: COLORS.yellow,
          textShadow: `12px 12px 0 ${COLORS.pink}`,
          scale: interpolate(frame, [0.2 * fps, 0.7 * fps], [0, 1], {
            ...clamp,
            easing: Easing.spring({ damping: 10 }),
            output: "perceptual-scale",
          }),
          rotate: interpolate(
            frame,
            [0.2 * fps, 0.7 * fps],
            ["-20deg", "-5deg"],
            {
              ...clamp,
              easing: Easing.spring({ damping: 10 }),
            },
          ),
        }}
      >
        {title}
      </div>
      {/* paint drip under the title */}
      <div style={{ display: "flex", gap: 70, height: 220, marginTop: -10 }}>
        {[0.9, 0.5, 1, 0.7].map((len, i) => (
          <div
            key={i}
            style={{
              width: 22,
              borderRadius: 11,
              background: COLORS.pink,
              height: interpolate(
                frame,
                [0.7 * fps, 2.2 * fps],
                [0, 220 * len],
                {
                  ...clamp,
                  easing: Easing.bezier(0.4, 0, 0.2, 1),
                },
              ),
            }}
          />
        ))}
      </div>
      {volume ? (
        <div
          style={{
            fontFamily: POSTER_FONT,
            fontSize: 96,
            color: COLORS.white,
            letterSpacing: 14,
            opacity: interpolate(frame, [1.2 * fps, 1.6 * fps], [0, 1], clamp),
          }}
        >
          {volume}
        </div>
      ) : null}
    </>
  );
};

export const TitleCard = Interactive.create({
  Component: TitleInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
    title: { type: "string", default: "BEAT TAPE", description: "Tape title" },
    volume: {
      type: "string",
      default: "VOL. 1",
      description: "Volume / subtitle",
    },
  },
});

// ---------- Scene 3: tracklist, one track per beat ----------

const TracklistInner = ({
  track1,
  track2,
  track3,
  track4,
}: {
  readonly track1: string;
  readonly track2: string;
  readonly track3: string;
  readonly track4: string;
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const beat = (60 / 90) * fps; // one beat at 90 BPM, in frames
  const tracks = [track1, track2, track3, track4];
  return (
    <>
      <div
        style={{
          fontFamily: POSTER_FONT,
          fontSize: 84,
          letterSpacing: 12,
          color: COLORS.cyan,
          marginBottom: 50,
          opacity: interpolate(frame, [0, 0.3 * fps], [0, 1], clamp),
        }}
      >
        TRACKLIST
      </div>
      {tracks.map((name, i) => (
        <div
          key={i}
          style={{
            display: "flex",
            alignItems: "baseline",
            gap: 30,
            width: 860,
            margin: "14px 0",
            opacity: interpolate(
              frame,
              [(i + 0.5) * beat, (i + 0.5) * beat + 6],
              [0, 1],
              clamp,
            ),
            translate: interpolate(
              frame,
              [(i + 0.5) * beat, (i + 0.5) * beat + 0.4 * fps],
              ["-120px 0px", "0px 0px"],
              {
                ...clamp,
                easing: Easing.spring({ damping: 16 }),
              },
            ),
          }}
        >
          <span
            style={{
              fontFamily: POSTER_FONT,
              fontSize: 64,
              color: COLORS.pink,
            }}
          >
            {String(i + 1).padStart(2, "0")}
          </span>
          <span
            style={{ fontFamily: TAG_FONT, fontSize: 92, color: COLORS.yellow }}
          >
            {name}
          </span>
        </div>
      ))}
    </>
  );
};

export const Tracklist = Interactive.create({
  Component: TracklistInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
    track1: { type: "string", default: "Track 1", description: "Track 1" },
    track2: { type: "string", default: "Track 2", description: "Track 2" },
    track3: { type: "string", default: "Track 3", description: "Track 3" },
    track4: { type: "string", default: "Track 4", description: "Track 4" },
  },
});

// ---------- Scene 4: call to action ----------

const OutNowInner = ({
  headline,
  platforms,
  handle,
}: {
  readonly headline: string;
  readonly platforms: string;
  readonly handle: string;
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <>
      <div
        style={{
          fontFamily: TAG_FONT,
          fontSize: 175,
          lineHeight: 1.05,
          textAlign: "center",
          color: COLORS.yellow,
          textShadow: `12px 12px 0 ${COLORS.pink}`,
          scale: interpolate(frame, [0, 0.5 * fps], [0.4, 1], {
            ...clamp,
            easing: Easing.spring({ damping: 9 }),
            output: "perceptual-scale",
          }),
        }}
      >
        {headline}
      </div>
      <div
        style={{
          fontFamily: POSTER_FONT,
          fontSize: 64,
          letterSpacing: 8,
          color: COLORS.white,
          marginTop: 30,
          opacity: interpolate(frame, [0.5 * fps, 0.9 * fps], [0, 1], clamp),
        }}
      >
        {platforms}
      </div>
      <div
        style={{
          fontFamily: POSTER_FONT,
          fontSize: 72,
          color: COLORS.night,
          background: COLORS.cyan,
          padding: "10px 40px",
          marginTop: 50,
          rotate: "-3deg",
          opacity: interpolate(frame, [1 * fps, 1.3 * fps], [0, 1], clamp),
          translate: interpolate(
            frame,
            [1 * fps, 1.3 * fps],
            ["0px 50px", "0px 0px"],
            {
              ...clamp,
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            },
          ),
        }}
      >
        {handle}
      </div>
    </>
  );
};

export const OutNow = Interactive.create({
  Component: OutNowInner,
  layout: "absolute-fill",
  schema: {
    ...Interactive.backgroundSchema,
    headline: { type: "string", default: "OUT NOW", description: "Headline" },
    platforms: {
      type: "string",
      default: "STREAM EVERYWHERE",
      description: "Where to listen",
    },
    handle: { type: "string", default: "@weez", description: "Social handle" },
  },
});
