import { useEffect, useState } from "react";
import { api, Entry, Resource } from "../api/client";
import { CrisisScreen } from "../components/Crisis";
import { EntryCard } from "../components/EntryCard";
import { FEELINGS, look } from "../lib/feelings";
import { SPEECH_NOTE, useDictation } from "../lib/media";

export function Voice() {
  const [tab, setTab] = useState<"record" | "history" | "patterns">("record");
  const [entries, setEntries] = useState<Entry[]>([]);
  const [text, setText] = useState("");
  const [feeling, setFeeling] = useState("");
  const [seconds, setSeconds] = useState(0);
  const [crisis, setCrisis] = useState<Resource[] | null>(null);
  const [error, setError] = useState("");
  const speech = useDictation((said) => setText((t) => `${t} ${said}`.trim().slice(0, 5000)));

  const load = () => api<Entry[]>("/entries?limit=200").then((all) => setEntries(all.filter((e) => e.source === "voice")));
  useEffect(() => { load().catch((e) => setError(e.message)); }, []);
  useEffect(() => {
    if (!speech.listening) return;
    const clock = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(clock);
  }, [speech.listening]);

  async function save() {
    try {
      const res = await api<{ crisis: boolean; resources: Resource[] }>("/entries", "POST", { text, feeling, intensity: 3, source: "voice" });
      if (res.crisis) setCrisis(res.resources);
      setText(""); setFeeling(""); setSeconds(0); setError("");
      await load();
      setTab("history");
    } catch (e) {
      setError((e as Error).message);
    }
  }

  const counts = Object.keys(FEELINGS)
    .map((name) => [name, entries.filter((e) => look(e).name === name).length] as const)
    .filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]);

  return (
    <>
      <h1>Voice Journal</h1>
      <p className="muted">Speak, reflect, understand your emotions</p>
      <div className="segment">
        <button aria-pressed={tab === "record"} onClick={() => setTab("record")}>Record</button>
        <button aria-pressed={tab === "history"} onClick={() => setTab("history")}>History ({entries.length})</button>
        <button aria-pressed={tab === "patterns"} onClick={() => setTab("patterns")}>Patterns</button>
      </div>

      {tab === "record" && (
        <>
          <section className="card center">
            <button className={`mic ${speech.listening ? "on" : ""}`} disabled={!speech.supported}
              aria-label={speech.listening ? "Stop listening" : "Start speaking"}
              onClick={() => (speech.listening ? speech.stop() : speech.start())}>{speech.listening ? "⏹" : "🎙️"}</button>
            <p className="say">{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</p>
            <p className="muted">{speech.listening ? "Listening…" : speech.supported ? "Tap to start" : "This browser cannot turn speech into text. You can type below."}</p>
            <p className="muted small">{SPEECH_NOTE}</p>
            {speech.problem && <p className="error">{speech.problem}</p>}
          </section>
          <section className="card stack">
            <textarea aria-label="What you said" rows={4} maxLength={5000} value={text} onChange={(e) => setText(e.target.value)} placeholder="Your words appear here. You can fix them." />
            <div className="tags">
              {Object.entries(FEELINGS).map(([name, f]) => (
                <button key={name} className="tag" aria-pressed={feeling === name} onClick={() => setFeeling(name)}>{f.emoji} {name}</button>
              ))}
            </div>
            {error && <p className="error" role="alert">{error}</p>}
            <button disabled={!text.trim() || !feeling} onClick={save}>Save to journal</button>
          </section>
        </>
      )}
      {tab === "history" && (entries.length ? entries.map((e) => <EntryCard key={e.id} entry={e} />) : <p className="muted">No voice entries yet.</p>)}
      {tab === "patterns" && (
        <section className="card">
          <p className="muted small">The feelings you chose for your voice entries. The sound of your voice is not analysed.</p>
          {counts.map(([name, n]) => (
            <div className="meter" key={name}><span>{FEELINGS[name].emoji} {name}</span>
              <i style={{ width: `${(100 * n) / counts[0][1]}%`, background: FEELINGS[name].color }} /><b>{n}</b></div>
          ))}
          {!counts.length && <p>Nothing to show yet.</p>}
        </section>
      )}
      {crisis && <CrisisScreen resources={crisis} onClose={() => setCrisis(null)} />}
    </>
  );
}
