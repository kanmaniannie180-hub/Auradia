import { Numbers } from "../components/Crisis";

export function Help() {
  return (
    <>
      <h1>Help</h1>
      <section className="card">
        <p>If you are in danger or thinking about harming yourself, please call now.</p>
        <Numbers />
      </section>
      <p className="muted small">Auradia checks entries for some risk phrases in English and Hinglish.
        It misses things. Do not rely on it to notice that you need help.</p>
    </>
  );
}
