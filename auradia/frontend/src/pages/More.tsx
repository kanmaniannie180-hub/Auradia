import { Link } from "react-router-dom";

const ITEMS = [
  ["/ripple", "🌊", "Ripple Effects", "Think before you act"], ["/capsule", "🔐", "Time Capsule", "Messages to your future self"],
  ["/voice", "🎙️", "Voice Journal", "Express through voice"], ["/coach", "🤖", "Mood Coach", "Guided support"],
  ["/nudges", "✨", "Nudges", "Gentle encouragement"], ["/lessons", "📚", "Short Lessons", "Small things to try"],
  ["/gratitude", "🌸", "Gratitude Wall", "Things that matter"], ["/mood", "🗺️", "Emotional Map", "Your mood history"],
  ["/insights", "💡", "Insights", "Patterns with evidence"], ["/memory", "🧠", "Memory", "What Auradia remembers"],
  ["/settings", "⚙️", "Settings", "Consent and your data"], ["/help", "💜", "Help", "People to call"],
];

export function More() {
  return (
    <>
      <h1>✨ Explore</h1>
      <p className="muted">Your wellbeing toolkit</p>
      <div className="grid2">
        {ITEMS.map(([to, emoji, label, about], i) => (
          <Link key={to} to={to} className={`card tint${i % 5}`}>
            <span className="big">{emoji}</span>{label}<small className="muted">{about}</small>
          </Link>
        ))}
      </div>
    </>
  );
}
