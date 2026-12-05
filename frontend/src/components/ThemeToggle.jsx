import { useState } from "react";
import { applyTheme, currentTheme } from "../lib/theme";
import { MoonIcon, SunIcon } from "./Icons";

export default function ThemeToggle() {
  const [theme, setTheme] = useState(currentTheme);
  const dark = theme === "dark";

  const toggle = () => {
    const next = dark ? "light" : "dark";
    applyTheme(next);
    setTheme(next);
  };

  return (
    <button
      className="theme-toggle"
      type="button"
      onClick={toggle}
      aria-pressed={dark}
      aria-label={dark ? "Włącz jasny motyw" : "Włącz ciemny motyw"}
      title={dark ? "Jasny motyw" : "Ciemny motyw"}
    >
      {dark ? <SunIcon /> : <MoonIcon />}
    </button>
  );
}
