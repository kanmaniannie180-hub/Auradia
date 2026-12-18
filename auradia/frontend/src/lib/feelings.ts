import type { Entry } from "../api/client";

export const FEELINGS: Record<string, { emoji: string; color: string }> = {
  happy: { emoji: "😊", color: "#fbbf24" },
  calm: { emoji: "😌", color: "#38bdf8" },
  neutral: { emoji: "😐", color: "#94a3b8" },
  sad: { emoji: "😢", color: "#818cf8" },
  stressed: { emoji: "😰", color: "#f87171" },
  angry: { emoji: "😤", color: "#fb923c" },
  anxious: { emoji: "😟", color: "#c084fc" },
  tired: { emoji: "😴", color: "#7dd3fc" },
  excited: { emoji: "🤩", color: "#f472b6" },
  grateful: { emoji: "🙏", color: "#34d399" },
};

const BY_MOOD = ["sad", "tired", "neutral", "calm", "happy"];

export function look(entry: Entry) {
  const name = entry.feeling ?? BY_MOOD[entry.mood - 1];
  return { name, label: name[0].toUpperCase() + name.slice(1), ...FEELINGS[name] };
}
