import { useEffect, useRef, useState } from "react";
import { softPad } from "../lib/media";

type Step = [string, number];
const RHYTHMS: { name: string; emoji: string; steps: Step[] }[] = [
  { name: "Relax", emoji: "😌", steps: [["Inhale", 4], ["Hold", 4], ["Exhale", 6]] },
  { name: "Deep Calm", emoji: "🌊", steps: [["Inhale", 4], ["Hold", 7], ["Exhale", 8]] },
  { name: "Box", emoji: "🟪", steps: [["Inhale", 4], ["Hold", 4], ["Exhale", 4], ["Hold", 4]] },
  { name: "Slow & Soft", emoji: "🕊️", steps: [["Inhale", 5], ["Hold", 5], ["Exhale", 7]] },
];

function Session({ steps, minutes, onEnd }: { steps: Step[]; minutes: number; onEnd: () => void }) {
  const [step, setStep] = useState(0);
  const [left, setLeft] = useState(minutes * 60);
  const [label, seconds] = steps[step % steps.length];

  useEffect(() => {
    const timer = setTimeout(() => setStep(step + 1), seconds * 1000);
    return () => clearTimeout(timer);
  }, [step, seconds]);
  useEffect(() => {
    const clock = setInterval(() => setLeft((v) => v - 1), 1000);
    return () => clearInterval(clock);
  }, []);

  // Grow on the in-breath, shrink on the out-breath, stay put on a hold.
  const previous = steps[(step + steps.length - 1) % steps.length][0];
  const big = label === "Inhale" || (label === "Hold" && previous === "Inhale");
  const [grown, setGrown] = useState(false);
  useEffect(() => { const t = setTimeout(() => setGrown(big), 30); return () => clearTimeout(t); }, [big]);

  return (
    <>
      <div className="breath" style={{ transform: `scale(${grown ? 1 : 0.55})`, transitionDuration: `${seconds}s` }} />
      <p className="say" role="status">{left > 0 ? label : "Well done 🌿"}</p>
      {left > 0 && <p>{Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</p>}
      <button onClick={onEnd}>{left > 0 ? "End session" : "Done"}</button>
    </>
  );
}

export function Calm() {
  const [rhythm, setRhythm] = useState(0);
  const [minutes, setMinutes] = useState(3);
  const [running, setRunning] = useState(false);
  const [sound, setSound] = useState(false);
  const stop = useRef<(() => void) | null>(null);

  useEffect(() => {
    if (sound) stop.current = softPad();
    return () => { stop.current?.(); stop.current = null; };
  }, [sound]);

  return (
    <div className="calmzone">
      <header>
        <h1>Calm Zone</h1>
        <button className="glass" aria-pressed={sound} aria-label="Soft sound" onClick={() => setSound(!sound)}>{sound ? "🔊" : "🔈"}</button>
      </header>
      {running ? (
        <div className="calm"><Session steps={RHYTHMS[rhythm].steps} minutes={minutes} onEnd={() => setRunning(false)} /></div>
      ) : (
        <>
          <h2>Choose your rhythm</h2>
          <p>Each pattern offers a different kind of calm</p>
          <div className="grid2">
            {RHYTHMS.map((r, i) => (
              <button key={r.name} className="glass" aria-pressed={rhythm === i} onClick={() => setRhythm(i)}>
                <strong>{r.emoji} {r.name}</strong>
                <small>{r.steps.map(([l, s]) => `${l} ${s}`).join(" · ")}</small>
              </button>
            ))}
          </div>
          <h2>Session duration</h2>
          <div className="durations">
            {[1, 3, 5, 10].map((m) => (
              <button key={m} className="glass" aria-pressed={minutes === m} onClick={() => setMinutes(m)}>{m} min</button>
            ))}
          </div>
          <button className="begin" onClick={() => setRunning(true)}>🌬️ Begin Session</button>
          <p className="small">Stop if you feel dizzy or uncomfortable.</p>
        </>
      )}
    </div>
  );
}
