import { continueRender, delayRender, staticFile } from "remotion";

// Graffiti tag for the big words, condensed poster type for everything else.
// Both fonts (SIL Open Font License) ship in public/fonts, so renders work
// offline and never wait on Google Fonts.
export const TAG_FONT = "Permanent Marker";
export const POSTER_FONT = "Anton";

const loadLocalFont = (family: string, file: string) => {
  if (typeof FontFace === "undefined") return;
  const handle = delayRender(`Loading ${family}`);
  const face = new FontFace(
    family,
    `url(${staticFile(`fonts/${file}`)}) format("woff2")`,
  );
  face
    .load()
    .then(() => {
      document.fonts.add(face);
      continueRender(handle);
    })
    .catch((err) => {
      console.error(`Could not load ${family}`, err);
      continueRender(handle);
    });
};

loadLocalFont(TAG_FONT, "PermanentMarker-Regular.woff2");
loadLocalFont(POSTER_FONT, "Anton-Regular.woff2");

export const COLORS = {
  // Pulled from Weez's navy-and-gold painting (public/painting.jpg).
  night: "#05060f",
  purple: "#1a1446",
  yellow: "#f0c96a", // gold vein
  pink: "#6f4cff", // violet from the deep pools
  cyan: "#c9dcf5", // pale blue from the top-left wash
  white: "#ffffff",
};
