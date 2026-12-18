import type { Entry } from "../api/client";

export function MoodChart({ entries }: { entries: Entry[] }) {
  const days = new Map<string, number[]>();
  for (const e of entries) {
    const day = new Date(e.created_at).toLocaleDateString("en-CA");
    days.set(day, [...(days.get(day) ?? []), e.mood]);
  }
  const points = [...days].sort().slice(-30).map(([day, v]) => ({
    day, t: Date.parse(day), mood: v.reduce((a, b) => a + b, 0) / v.length,
  }));
  if (points.length < 2) return null;
  const span = points[points.length - 1].t - points[0].t;
  const x = (t: number) => 28 + ((t - points[0].t) / span) * 540;
  const y = (mood: number) => 130 - ((mood - 1) / 4) * 115;

  return (
    <figure className="card">
      <figcaption>Self-rated mood, last {points.length} days with entries</figcaption>
      <svg viewBox="0 0 580 150" role="img" aria-label="Line chart of daily average mood from 1 to 5">
        {[1, 2, 3, 4, 5].map((m) => (
          <g key={m}>
            <line x1="28" x2="568" y1={y(m)} y2={y(m)} className="grid" />
            <text x="6" y={y(m) + 4}>{m}</text>
          </g>
        ))}
        <polyline points={points.map((p) => `${x(p.t)},${y(p.mood)}`).join(" ")} />
        {points.map((p) => (
          <circle key={p.day} cx={x(p.t)} cy={y(p.mood)} r="3.5">
            <title>{`${p.day}: ${p.mood.toFixed(1)}`}</title>
          </circle>
        ))}
      </svg>
    </figure>
  );
}
