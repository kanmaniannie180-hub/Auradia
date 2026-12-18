import { useState } from "react";

const LESSONS = [
  ["🌬️", "A slower out-breath", "1 min", "Breathe in for four counts and out for six. Repeat five times. Many people find a longer out-breath settling. Stop if you feel dizzy.", "Try it once, then notice your shoulders."],
  ["🏷️", "Name the feeling", "1 min", "Swap \"I feel bad\" for a closer word: tired, let down, nervous, left out. A clearer word can show what you need.", "Which word fits you right now?"],
  ["🖐️", "Five, four, three, two, one", "2 min", "Notice five things you see, four you can touch, three you hear, two you smell and one you taste. It brings attention back to where you are.", "Do one round where you are sitting."],
  ["🌙", "Winding down", "2 min", "Pick a time to put screens away. Keep wake-up time about the same each day. If your mind is busy, write the thought down for tomorrow.", "Choose tonight's screen-off time."],
  ["✋", "Saying no kindly", "1 min", "Thank them, say no, and stop there. \"Thanks for asking, I can't this time.\" A long excuse invites a debate.", "Practise the sentence out loud."],
  ["🌱", "Three good things", "2 min", "Before bed, note three things that went alright, however small, and why each happened.", "Add one to your gratitude wall."],
];
const KEY = "auradia_lessons";

export function Lessons() {
  const [done, setDone] = useState<string[]>(() => { try { return JSON.parse(localStorage.getItem(KEY) ?? "[]"); } catch { return []; } });
  const [open, setOpen] = useState("");

  function mark(title: string) {
    const next = done.includes(title) ? done.filter((t) => t !== title) : [...done, title];
    setDone(next);
    localStorage.setItem(KEY, JSON.stringify(next));
  }

  return (
    <>
      <h1>📚 Short Lessons</h1>
      <p className="muted">{done.length} of {LESSONS.length} done</p>
      {LESSONS.map(([emoji, title, length, body, action]) => (
        <section className="card" key={title}>
          <button className="link keepsake" aria-expanded={open === title} onClick={() => setOpen(open === title ? "" : title)}>
            <strong>{emoji} {title} {done.includes(title) && "✓"}</strong><small className="muted">{length}</small>
          </button>
          {open === title && (
            <>
              <p>{body}</p><p><strong>Try this:</strong> {action}</p>
              <button className="secondary" onClick={() => mark(title)}>{done.includes(title) ? "Mark as not done" : "Mark as done"}</button>
            </>
          )}
        </section>
      ))}
    </>
  );
}
