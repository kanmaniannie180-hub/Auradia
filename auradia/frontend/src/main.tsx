import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { token } from "./api/client";
import { Ambient } from "./components/Ambient";
import { Splash } from "./components/Splash";
import { Effects } from "./components/Effects";
import { period } from "./lib/time";
import { Icon } from "./components/Icon";
import { Calm } from "./pages/Calm";
import { Help } from "./pages/Help";
import { Insights } from "./pages/Insights";
import { Home } from "./pages/Home";
import { Journal } from "./pages/Journal";
import { Capsule } from "./pages/Capsule";
import { Coach } from "./pages/Coach";
import { Gratitude } from "./pages/Gratitude";
import { Lessons } from "./pages/Lessons";
import { Nudges } from "./pages/Nudges";
import { Ripple } from "./pages/Ripple";
import { Voice } from "./pages/Voice";
import { MemoryPage } from "./pages/Memory";
import { MoodMap } from "./pages/MoodMap";
import { More } from "./pages/More";
import { Settings } from "./pages/Settings";
import { SignIn } from "./pages/SignIn";
import "./styles.css";

function Back() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  if (pathname === "/") return null;
  return <button className="link back" onClick={() => navigate(-1)}>‹ Back</button>;
}

/** The background follows the time of day, checked once a minute. */
function useSky() {
  useEffect(() => {
    const paint = () => { document.body.dataset.time = period().name; };
    paint();
    const timer = setInterval(paint, 60_000);
    return () => clearInterval(timer);
  }, []);
}

function App() {
  useSky();
  const [signedIn, setSignedIn] = useState(!!token.get());
  return (
    <BrowserRouter>
      <Splash />
      <Ambient />
      <Effects />
      <Routes>
        <Route path="/help" element={<main className="narrow"><Help /><Link to="/">Back</Link></main>} />
        <Route path="*" element={signedIn ? (
          <>
            <main className="narrow">
              <Back />
              <Routes>
                <Route path="/journal" element={<Journal />} />
                <Route path="/mood" element={<MoodMap />} />
                <Route path="/calm" element={<Calm />} />
                <Route path="/gratitude" element={<Gratitude />} />
                <Route path="/capsule" element={<Capsule />} />
                <Route path="/ripple" element={<Ripple />} />
                <Route path="/coach" element={<Coach />} />
                <Route path="/voice" element={<Voice />} />
                <Route path="/nudges" element={<Nudges />} />
                <Route path="/lessons" element={<Lessons />} />
                <Route path="/more" element={<More />} />
                <Route path="/insights" element={<Insights />} />
                <Route path="/memory" element={<MemoryPage />} />
                <Route path="/settings" element={<Settings onSignOut={() => window.location.assign("/")} />} />
                <Route path="*" element={<Home />} />
              </Routes>
            </main>
            <nav>
              <NavLink to="/" end><Icon name="home" />Home</NavLink>
              <NavLink to="/mood"><Icon name="mood" />Mood</NavLink>
              <Link to="/journal" className="fab" aria-label="Log how you feel"><Icon name="plus" /></Link>
              <NavLink to="/calm"><Icon name="calm" />Calm</NavLink>
              <NavLink to="/more"><Icon name="more" />More</NavLink>
            </nav>
          </>
        ) : (
          <>
            <SignIn onDone={() => setSignedIn(true)} />
            <p className="center"><Link to="/help">Need help now?</Link></p>
          </>
        )} />
      </Routes>
    </BrowserRouter>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
