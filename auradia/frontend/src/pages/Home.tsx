import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Entry, Insight, timezone } from "../api/client";
import { look } from "../lib/feelings";
import { ago, period, streak } from "../lib/time";

export const NAME_KEY = "auradia_name";
type Note = { id: string; text: string; created_at: string };
const tz = encodeURIComponent(timezone);
const QUICK = [
  ["/journal", "🫧", "Mood"], ["/calm", "🧘", "Breathe"], ["/voice", "🎙️", "Journal"],
  ["/gratitude", "🌱", "Gratitude"], ["/coach", "🤖", "Coach"],
];

export function Home() {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [note, setNote] = useState<Note | null>(null);
  const [insight, setInsight] = useState<Insight | null>(null);
  const name = localStorage.getItem(NAME_KEY);

  useEffect(() => {
    api<Entry[]>("/entries?limit=200").then(setEntries).catch(() => {});
    api<Note[]>(`/keepsakes?kind=gratitude&tz=${tz}`).then((n) => setNote(n[0] ?? null)).catch(() => {});
    // Without analysis consent there is simply no insight to show.
    api<{ insights: Insight[] }>(`/insights?tz=${tz}`)
      .then((r) => setInsight(r.insights.find((i) => i.type === "time_of_day") ?? r.insights[0] ?? null))
      .catch(() => {});
  }, []);

  const last = entries[0];
  const feel = last && look(last);
  const days = streak(entries);
  const now = period();
  const heavy = last && ["sad", "stressed", "angry", "anxious", "tired"].includes(look(last).name);
  const today = last && new Date(last.created_at).toDateString() === new Date().toDateString();

  return (
    <>
      <header className="top">
        <div>
          <h1>{now.emoji} {now.text}{name ? `, ${name}` : ""}</h1>
          <p className="muted">{today && heavy ? "I'm here for you. Take it easy 💜" : now.line}</p>
        </div>
        <Link to="/help" className="heart" aria-label="Help now">💜</Link>
      </header>

      {last && feel ? (
        <Link to="/mood" className="card last">
          <span className="orb" style={{ ["--c" as string]: feel.color }}>{feel.emoji}</span>
          <span>
            <strong>{feel.label}</strong>
            <span className="dots" aria-label={`Intensity ${last.intensity ?? 3} of 5`}>
              {[1, 2, 3, 4, 5].map((i) => <i key={i} className={i <= (last.intensity ?? 3) ? "on" : ""} />)}
              <small>{ago(last.created_at)}</small>
            </span>
          </span>
          <span className="arrow">→</span>
        </Link>
      ) : <Link to="/journal" className="card">Log your first feeling →</Link>}

      <section className="foryou">
        <span className="tile">🫧</span>
        <div>
          <small>✨ FOR YOU</small>
          <p>{today ? "See what your recent days are showing" : "Take a moment to check in with yourself"}</p>
          <Link to={today ? "/insights" : "/journal"}>{today ? "Open insights →" : "Log mood →"}</Link>
        </div>
      </section>

      <div className="pair">
        <section className="card">
          <small className="label">STREAK</small>
          <div className="ringrow">
            <span className="ring" style={{ ["--p" as string]: `${Math.min(days, 30) / 0.3}%` }}><b>{days}</b></span>
            <span><strong>Day streak</strong><br /><span className="muted small">
              {days < 30 ? `${30 - days} days to goal` : "Goal reached"}</span></span>
          </div>
        </section>
        <Link to="/gratitude" className="card">
          <small className="label gold">GRATITUDE</small>
          <p>{note?.text ?? "Write one good thing from today"}</p>
          {note && <span className="muted small">{ago(note.created_at)}</span>}
        </Link>
      </div>

      <small className="label">QUICK ACCESS</small>
      <div className="quick">
        {QUICK.map(([to, emoji, label]) => (
          <Link key={label} to={to}><span className="tile">{emoji}</span>{label}</Link>
        ))}
      </div>

      {insight && (
        <Link to="/insights" className="card weekly">
          <span className="tile">📈</span>
          <span><small className="label">WEEKLY INSIGHT</small><br />{insight.text}</span>
        </Link>
      )}
    </>
  );
}
