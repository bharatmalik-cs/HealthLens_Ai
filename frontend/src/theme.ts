import type { CSSProperties } from "react";

export const colors = {
  bg: "#0B1220",
  surface: "#121B2E",
  surface2: "#1A2540",
  border: "#263454",
  accent: "#4C9EFF",
  accentDim: "rgba(76,158,255,0.12)",
  warn: "#F0954D",
  warnDim: "rgba(240,149,77,0.12)",
  danger: "#E15B5B",
  dangerDim: "rgba(225,91,91,0.12)",
  text: "#EEF2FA",
  textMuted: "#8B96B3",
};

export const card: CSSProperties = {
  background: colors.surface,
  border: `1px solid ${colors.border}`,
};

export const input: CSSProperties = {
  background: colors.bg,
  border: `1px solid ${colors.border}`,
  color: colors.text,
};

export const buttonPrimary: CSSProperties = {
  background: colors.accent,
  color: "#0A1120",
};
