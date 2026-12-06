import { loadFont as loadMarker } from "@remotion/google-fonts/PermanentMarker";
import { loadFont as loadAnton } from "@remotion/google-fonts/Anton";

// Graffiti tag for the big words, condensed poster type for everything else.
export const { fontFamily: TAG_FONT } = loadMarker("normal", {
  weights: ["400"],
  subsets: ["latin"],
});
export const { fontFamily: POSTER_FONT } = loadAnton("normal", {
  weights: ["400"],
  subsets: ["latin"],
});

export const COLORS = {
  night: "#0b0414",
  purple: "#3a1460",
  yellow: "#ffd23f",
  pink: "#ff3d7f",
  cyan: "#3df5ff",
  white: "#ffffff",
};
