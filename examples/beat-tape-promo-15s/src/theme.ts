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
  // Pulled from Weez's navy-and-gold painting (public/painting.jpg).
  night: "#05060f",
  purple: "#1a1446",
  yellow: "#f0c96a", // gold vein
  pink: "#6f4cff", // violet from the deep pools
  cyan: "#c9dcf5", // pale blue from the top-left wash
  white: "#ffffff",
};
