import {
  AbsoluteFill,
  Composition,
  Easing,
  Interactive,
  interpolate,
  Sequence,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

type Props = {
  readonly title: string;
  readonly subtitle: string;
};

export const MyComposition = () => {
  return (
    <Composition
      id="BeatTapePromo"
      component={MyComponent}
      durationInFrames={150}
      fps={30}
      width={1080}
      height={1080}
      defaultProps={{ title: "WEEZ", subtitle: "NEW BEAT TAPE • OUT NOW" }}
    />
  );
};

const BPM = 90;

const Bars = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const beat = (frame / fps) * (BPM / 60);
  const pulse = Math.exp(-6 * (beat % 1));
  return (
    <AbsoluteFill
      style={{ justifyContent: "flex-end", alignItems: "flex-end", flexDirection: "row", gap: 14, padding: 60 }}
    >
      {new Array(16).fill(0).map((_, i) => {
        const h = 60 + 260 * pulse * (0.4 + 0.6 * Math.abs(Math.sin(i * 1.7 + beat * 0.9)));
        return <div key={i} style={{ flex: 1, height: h, background: i % 2 ? "#ff3d7f" : "#ffd23f", borderRadius: 6 }} />;
      })}
    </AbsoluteFill>
  );
};

const Title = ({ title }: { title: string }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <Interactive.Div
      name="Title"
      style={{
        fontFamily: "Impact, 'Arial Black', sans-serif",
        fontSize: 300,
        color: "#ffd23f",
        letterSpacing: 8,
        textShadow: "12px 12px 0 #ff3d7f, 24px 24px 0 #1b0b2e",
        scale: interpolate(frame, [0, 0.8 * fps], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.spring({ damping: 12 }),
          output: "perceptual-scale",
        }),
        rotate: interpolate(frame, [0, 0.8 * fps], ["-12deg", "-4deg"], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.spring({ damping: 12 }),
        }),
      }}
    >
      {title}
    </Interactive.Div>
  );
};

const Subtitle = ({ subtitle }: { subtitle: string }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <Interactive.Div
      name="Subtitle"
      style={{
        fontFamily: "'Arial Black', sans-serif",
        fontSize: 56,
        color: "white",
        marginTop: 40,
        opacity: interpolate(frame, [0, 0.5 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
        translate: interpolate(frame, [0, 0.5 * fps], ["0px 60px", "0px 0px"], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.16, 1, 0.3, 1),
        }),
      }}
    >
      {subtitle}
    </Interactive.Div>
  );
};

export const MyComponent: React.FC<Props> = ({ title, subtitle }) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 40%, #3a1460, #0b0414 70%)" }}>
      <Bars />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", paddingBottom: 200 }}>
        <Title title={title} />
        <Sequence from={1 * fps} layout="none">
          <Subtitle subtitle={subtitle} />
        </Sequence>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
