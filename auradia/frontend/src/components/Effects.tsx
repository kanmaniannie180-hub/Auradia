import { useEffect, useRef } from "react";

const TILTS = ".card, .foryou, .tile, .orb";

/** Glowing cursor trail and 3D tilt, for mouse users who have not asked for less motion. */
export function Effects() {
  const dot = useRef<HTMLDivElement>(null);
  const glow = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!matchMedia("(pointer: fine)").matches || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let x = -100, y = -100, gx = -100, gy = -100, frame = 0;
    let tilted: HTMLElement | null = null;

    const reset = () => { if (tilted) tilted.style.transform = ""; tilted = null; };
    const move = (e: PointerEvent) => {
      x = e.clientX; y = e.clientY;
      const target = e.target as Element;
      glow.current!.classList.toggle("over", !!target.closest("a, button"));
      const next = target.closest<HTMLElement>(TILTS);
      if (next !== tilted) reset();
      // Forms and fields stay still so typing is comfortable.
      if (!next || next.querySelector("input, textarea") || next.matches("form") || next.classList.contains("float")) return;
      tilted = next;
      const box = next.getBoundingClientRect();
      const dx = (x - box.left) / box.width - 0.5;
      const dy = (y - box.top) / box.height - 0.5;
      next.style.transform = `perspective(700px) rotateX(${-dy * 9}deg) rotateY(${dx * 9}deg) translateZ(6px)`;
    };
    const tick = () => {
      gx += (x - gx) * 0.14; gy += (y - gy) * 0.14;
      dot.current!.style.translate = `${x}px ${y}px`;
      glow.current!.style.translate = `${gx}px ${gy}px`;
      frame = requestAnimationFrame(tick);
    };
    const click = (e: PointerEvent) => {
      const ripple = document.createElement("i");
      ripple.className = "tap";
      ripple.style.left = `${e.clientX}px`;
      ripple.style.top = `${e.clientY}px`;
      document.body.append(ripple);
      setTimeout(() => ripple.remove(), 700);
    };
    addEventListener("pointermove", move);
    addEventListener("pointerdown", click);
    document.documentElement.addEventListener("pointerleave", reset);
    tick();
    return () => {
      removeEventListener("pointermove", move);
      removeEventListener("pointerdown", click);
      document.documentElement.removeEventListener("pointerleave", reset);
      cancelAnimationFrame(frame);
    };
  }, []);

  return (
    <div aria-hidden="true">
      <div className="cursor-glow" ref={glow} />
      <div className="cursor-dot" ref={dot} />
    </div>
  );
}
