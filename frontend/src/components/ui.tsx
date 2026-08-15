import type { ReactNode } from "react";
import { colors, card, input } from "../theme";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`rounded-xl p-6 ${className}`} style={card}>
      {children}
    </div>
  );
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block mb-4">
      <span className="text-xs font-mono block mb-1.5" style={{ color: colors.textMuted }}>
        {label}
      </span>
      {children}
    </label>
  );
}

export function TextInput(props: React.InputHTMLAttributes<HTMLInputElement>) {
  return <input {...props} className={`w-full rounded-md px-3 py-2 text-sm ${props.className ?? ""}`} style={{ ...input, ...props.style }} />;
}

export function Select(props: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...props} className={`w-full rounded-md px-3 py-2 text-sm ${props.className ?? ""}`} style={{ ...input, ...props.style }} />;
}

export function Button({
  children,
  variant = "primary",
  className = "",
  ...rest
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" }) {
  const style =
    variant === "primary"
      ? { background: colors.accent, color: "#08201A" }
      : { background: "transparent", color: colors.textMuted, border: `1px solid ${colors.border}` };
  return (
    <button
      {...rest}
      className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium hover:opacity-90 disabled:opacity-40 transition-opacity ${className}`}
      style={style}
    >
      {children}
    </button>
  );
}

export function Badge({ tone = "neutral", children }: { tone?: "neutral" | "good" | "warn" | "danger"; children: ReactNode }) {
  const toneColors = {
    neutral: { bg: colors.surface2, fg: colors.textMuted },
    good: { bg: colors.accentDim, fg: colors.accent },
    warn: { bg: colors.warnDim, fg: colors.warn },
    danger: { bg: colors.dangerDim, fg: colors.danger },
  }[tone];
  return (
    <span className="text-xs font-mono px-2.5 py-1 rounded-full" style={{ background: toneColors.bg, color: toneColors.fg }}>
      {children}
    </span>
  );
}
