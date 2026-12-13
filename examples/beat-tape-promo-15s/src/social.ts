import type { CaptionLine } from "./Captions";

// Captions for the Instagram cuts. Times are seconds and line up with the
// scene changes (2.8 s, 6.3 s, 10.5 s). Wrap a word in *stars* to paint it gold.
// Change the words here, then re-render (see README).

const shared: CaptionLine[] = [
  { from: 0.15, to: 2.75, text: "*Weez* Pop Beats presents" },
  { from: 2.8, to: 6.3, text: "the brand new *Weez Beat Tapes*" },
  { from: 6.4, to: 8.5, text: "four beats cooked up on the *MPC*" },
  { from: 8.5, to: 10.45, text: "which one hits *hardest?*" },
];

// Reel: people comment, so the ask is a comment keyword you answer by DM.
export const REEL_CAPTIONS: CaptionLine[] = [
  ...shared,
  { from: 10.55, to: 12.6, text: "out now, stream it *everywhere*" },
  { from: 12.6, to: 14.85, text: "comment *TAPE* and I'll DM you the link" },
];

// Story: a reply to a Story lands in your DMs, so the ask is a reply.
export const STORY_CAPTIONS: CaptionLine[] = [
  ...shared,
  { from: 10.55, to: 12.6, text: "out now, stream it *everywhere*" },
  { from: 12.6, to: 14.85, text: "reply *TAPE* and I'll send you the link" },
];

// Safe-zone layout shared by both cuts (1080x1920):
// Reels cover roughly the bottom 400 px (caption, audio, username) and the
// right 120 px (like, comment, share); Stories cover the top 250 px
// (progress bar, profile) and the bottom 340 px (reply bar).
// So the scenes move up a little, the captions sit under them at y=1110,
// and the spectrum bars stop at y=1520, above both apps' buttons.
export const SOCIAL_LAYOUT = {
  sceneShift: 180,
  captionTop: 1110,
  barsBottom: 400,
  barsMaxHeight: 190,
} as const;
