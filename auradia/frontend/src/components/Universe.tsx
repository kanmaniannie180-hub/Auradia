import { useState } from "react";
import type { Entry } from "../api/client";
import { look } from "../lib/feelings";

// Fixed slots so bubbles never sit on top of each other.
const SLOTS = [[8, 12], [38, 6], [70, 14], [22, 40], [55, 36], [82, 46], [6, 66], [36, 70], [64, 68], [84, 76]];

export function Universe({ entries }: { entries: Entry[] }) {
  const [open, setOpen] = useState<Entry | null>(null);
  const recent = entries.slice(0, SLOTS.length);
  if (!recent.length) return null;
  const chosen = open && recent.find((e) => e.id === open.id);

  return (
    <section>
      <h2>Your emotional universe</h2>
      <div className="universe">
        {recent.map((e, i) => (
          <button type="button" key={e.id} className="orb float"
            aria-label={`${look(e).label}, ${new Date(e.created_at).toLocaleDateString()}`}
            aria-pressed={chosen?.id === e.id}
            onClick={() => setOpen(chosen?.id === e.id ? null : e)}
            style={{
              left: `${SLOTS[i][0]}%`, top: `${SLOTS[i][1]}%`, animationDelay: `${-i * 0.7}s`,
              width: i < 3 ? 54 : 42, height: i < 3 ? 54 : 42,
              ["--c" as string]: look(e).color,
            }}>
            {look(e).emoji}
          </button>
        ))}
        {chosen && (
          <div className="bubble-detail">
            <strong>{look(chosen).label}</strong>{" "}
            <span className="muted small">{new Date(chosen.created_at).toLocaleDateString([], { dateStyle: "medium" })}</span>
            <p>{chosen.text}</p>
          </div>
        )}
      </div>
    </section>
  );
}
