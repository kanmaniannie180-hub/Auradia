import type { Entry } from "../api/client";

/** Everything time-based follows the clock and time zone of the device. */
export function period(hour = new Date().getHours()) {
  if (hour >= 5 && hour < 12) return { name: "morning", text: "Good morning", emoji: "🌤️", line: "Ready for a new day? ✨" };
  if (hour >= 12 && hour < 17) return { name: "afternoon", text: "Good afternoon", emoji: "☀️", line: "You're doing wonderful 🌿" };
  if (hour >= 17 && hour < 21) return { name: "evening", text: "Good evening", emoji: "🌅", line: "Let the day slow down 🌿" };
  return { name: "night", text: "Good night", emoji: "🌙", line: "Time to rest and recharge 🌙" };
}

/** Days in a row with an item, counting back from today or yesterday. */
export function streak(items: Pick<Entry, "created_at">[]) {
  const days = new Set(items.map((e) => new Date(e.created_at).toDateString()));
  const day = new Date();
  if (!days.has(day.toDateString())) day.setDate(day.getDate() - 1);
  let count = 0;
  for (; days.has(day.toDateString()); day.setDate(day.getDate() - 1)) count++;
  return count;
}

export function ago(iso: string) {
  const days = Math.floor((Date.now() - Date.parse(iso)) / 86_400_000);
  if (days < 1) return "today";
  if (days < 30) return `${days} day${days === 1 ? "" : "s"} ago`;
  const months = Math.floor(days / 30);
  return `${months} month${months === 1 ? "" : "s"} ago`;
}

export const shortDay = (iso: string) => new Date(iso).toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" });
