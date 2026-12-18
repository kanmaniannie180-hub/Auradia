import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, timezone } from "../api/client";
import { ago, shortDay } from "../lib/time";

type Nudge = { id?: string; category: string; text: string; link: string; created_at?: string };
const LOOK: Record<string, [string, string]> = {
  calming: ["🌬️", "Calming"], motivational: ["🔥", "Motivational"], reflective: ["💭", "Reflective"],
  reassuring: ["💜", "Reassuring"], celebratory: ["🌱", "Celebratory"], corrective: ["🌙", "Pause & reflect"],
};

function Card({ n }: { n: Nudge }) {
  const [emoji, label] = LOOK[n.category];
  return (
    <section className={`card nudge ${n.category}`}>
      <small className="label">{emoji} {label.toUpperCase()}{n.created_at && ` · ${shortDay(n.created_at)} (${ago(n.created_at)})`}</small>
      <p>{n.text}</p>
      <Link to={n.link}>Open →</Link>
    </section>
  );
}

export function Nudges() {
  const [past, setPast] = useState<Nudge[]>([]);
  const [fresh, setFresh] = useState<Nudge | null>(null);
  const [error, setError] = useState("");
  const load = () => api<Nudge[]>("/keepsakes?kind=nudge").then(setPast).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  async function ask() {
    try {
      setFresh(await api<Nudge>(`/nudges?tz=${encodeURIComponent(timezone)}`, "POST"));
      setError("");
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <>
      <h1>✨ Nudges</h1>
      <p className="muted">A gentle note based on your latest check-ins and the time of day.</p>
      <button className="begin" onClick={ask}>Give me a nudge</button>
      {error && <p className="error" role="alert">{error} <Link to="/settings">Settings</Link></p>}
      {fresh && <Card n={fresh} />}
      <h2>Past nudges</h2>
      {past.length === 0 && <p className="muted">None yet. They are kept here once you ask.</p>}
      {past.map((n) => <Card key={n.id} n={n} />)}
    </>
  );
}
