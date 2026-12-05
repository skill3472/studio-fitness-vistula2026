import { storage } from "./storage";

const THEME_KEY = "vf.theme";

export const currentTheme = () => (document.documentElement.dataset.theme === "dark" ? "dark" : "light");

export const applyTheme = theme => {
  document.documentElement.dataset.theme = theme;
  storage.set(THEME_KEY, theme);
};
