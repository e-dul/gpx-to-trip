export const lasted = (s: number) =>
  s < 60 ? `${Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.floor(s % 60)} s`;

export const clock = (s: number) =>
  `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

export const thousands = (n: number) => n.toLocaleString("en");

/** A shell call without what every call starts with. */
export function shortCall(call: string): string {
  const text = call
    .replace(/^export PATH="[^"]*"\s*(&&|;)\s*/, "")
    .replace(/^R=\S+?;?\s+/, "")
    .replace(/^uv run /, "");
  return text.length > 110 ? `${text.slice(0, 109)}…` : text;
}
