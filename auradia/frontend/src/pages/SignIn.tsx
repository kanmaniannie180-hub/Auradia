import { FormEvent, useState } from "react";
import { api, token } from "../api/client";

export function SignIn({ onDone }: { onDone: () => void }) {
  const [register, setRegister] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [adult, setAdult] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api<{ access_token: string }>(
        register ? "/auth/register" : "/auth/login", "POST",
        register ? { email, password, is_adult: adult } : { email, password });
      token.set(res.access_token);
      onDone();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="narrow signin">
      <span className="moon" aria-hidden="true">🌙</span>
      <h1>Auradia</h1>
      <p className="muted">Notice patterns in your own days, and see the entries behind each one.</p>
      <form className="card" onSubmit={submit}>
        <label>Email
          <input type="email" autoComplete="email" required value={email}
            onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>Password
          <input type="password" required minLength={8} value={password}
            autoComplete={register ? "new-password" : "current-password"}
            onChange={(e) => setPassword(e.target.value)} />
        </label>
        {register && (
          <label className="check">
            <input type="checkbox" required checked={adult} onChange={(e) => setAdult(e.target.checked)} />
            I am 18 or older
          </label>
        )}
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{register ? "Create account" : "Sign in"}</button>
        <button type="button" className="link" onClick={() => { setRegister(!register); setError(""); }}>
          {register ? "I already have an account" : "Create a new account"}
        </button>
      </form>
      <p className="muted small">A wellbeing tool. It does not diagnose, treat or counsel.</p>
    </main>
  );
}
