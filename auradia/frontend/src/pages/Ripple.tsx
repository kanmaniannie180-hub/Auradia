import { useEffect, useState } from "react";
import { api, Resource } from "../api/client";
import { CrisisScreen } from "../components/Crisis";
import { SPEECH_NOTE, useDictation } from "../lib/media";
import { shortDay } from "../lib/time";

type Result = {
  text?: string; created_at?: string; tone: string; verdict: "go" | "pause" | "rethink";
  good: string[]; risks: string[]; advice: string; question: string;
};
const VERDICT = { go: "🌿 Looks positive. Go gently.", pause: "⏸️ Pause first.", rethink: "🛑 Think again." };
const SAMPLES = ["I want to apologise to my friend", "I want to shout at my brother", "I want to quit my course", "I want to ask for help"];

function Waves({ r }: { r: Result }) {
  return (
    <section className={`card verdict ${r.verdict}`}>
      {r.text && <p className="muted small">{r.created_at && shortDay(r.created_at)} · “{r.text}”</p>}
      <div className="waves" aria-hidden="true"><i /><i /><i /></div>
      <h2>{VERDICT[r.verdict]}</h2>
      <p>This sounds <strong>{r.tone}</strong>.</p>
      <strong>Good ripples</strong><ul>{r.good.map((g) => <li key={g}>{g}</li>)}</ul>
      <strong>Risky ripples</strong><ul>{r.risks.map((g) => <li key={g}>{g}</li>)}</ul>
      <p>{r.advice}</p>
      <p className="muted">Ask yourself: {r.question}</p>
    </section>
  );
}

export function Ripple() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [past, setPast] = useState<Result[]>([]);
  const [crisis, setCrisis] = useState<Resource[] | null>(null);
  const [error, setError] = useState("");
  const speech = useDictation((said) => setText((t) => `${t} ${said}`.trim().slice(0, 600)));

  const load = () => api<Result[]>("/keepsakes?kind=ripple").then(setPast).catch(() => {});
  useEffect(() => { load(); }, []);

  async function check() {
    setError(""); setResult(null);
    try {
      const res = await api<Result & { crisis: boolean; resources: Resource[] }>("/ripples", "POST", { text });
      if (res.crisis) setCrisis(res.resources);
      else { setResult(res); await load(); }
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <>
      <h1>🌊 Ripple Effects</h1>
      <p className="muted">Think before you act. See the waves.</p>
      <section className="card stack">
        <label className="label">What are you thinking of doing?
          <textarea rows={3} maxLength={600} value={text} onChange={(e) => setText(e.target.value)} placeholder="e.g. I want to confront my friend about what they said…" /></label>
        {speech.supported && (
          <>
            <button className="secondary" onClick={() => (speech.listening ? speech.stop() : speech.start())}>{speech.listening ? "⏹ Stop" : "🎙️ Speak instead"}</button>
            <span className="muted small">{SPEECH_NOTE}</span>
          </>
        )}
        <div className="tags">{SAMPLES.map((s) => <button key={s} className="tag" onClick={() => setText(s)}>{s}</button>)}</div>
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={text.trim().length < 3} onClick={check}>✨ See the Ripples</button>
        <span className="muted small">Answers come from a small set of samples, so treat them as prompts to think, not predictions.</span>
      </section>
      {result && <Waves r={result} />}
      {past.length > 0 && (
        <details><summary>Past ripples ({past.length})</summary>{past.map((r, i) => <Waves key={i} r={r} />)}</details>
      )}
      {crisis && <CrisisScreen resources={crisis} onClose={() => setCrisis(null)} />}
    </>
  );
}
