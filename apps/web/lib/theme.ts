export const THEME_KEY = "theme";

/**
 * Runs in <head>, before the page is drawn: uses the saved theme, or the computer's
 * setting if nothing is saved. Doing this in React would flash the wrong colors first.
 */
export const THEME_SCRIPT = `
try {
  var saved = localStorage.getItem("${THEME_KEY}");
  var dark = saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
} catch (error) {}
`;
