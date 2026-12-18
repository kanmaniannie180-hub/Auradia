import { useEffect, useState } from "react";
import { Ambient } from "./Ambient";

export function Splash() {
  const [show, setShow] = useState(() => !sessionStorage.getItem("auradia_splash"));
  useEffect(() => {
    if (!show) return;
    const timer = setTimeout(close, 2200);
    return () => clearTimeout(timer);
  }, [show]);

  function close() {
    sessionStorage.setItem("auradia_splash", "1");
    setShow(false);
  }

  if (!show) return null;
  return (
    <button type="button" className="splash" onClick={close} aria-label="Skip intro">
      <Ambient />
      <span className="scene">
        <i className="halo" /><i className="halo two" /><i className="halo three" />
        <span className="moon">🌙</span>
      </span>
      <strong>Auradia</strong>
      <span className="muted">Your quiet space within.</span>
    </button>
  );
}
