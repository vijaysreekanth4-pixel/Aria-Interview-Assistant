import { createContext, lazy, Suspense, useContext, useEffect, useState } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { api } from "./api.js";
import AuthPage from "./pages/AuthPage.jsx";
import WaveBackground from "./components/WaveBackground.jsx";
import StartPage from "./pages/StartPage.jsx";
const InterviewRoom = lazy(() => import("./pages/InterviewRoom.jsx"));   // interview room loads only when needed
const ReportPage = lazy(() => import("./pages/ReportPage.jsx"));            // charts load only here
import HRDashboard from "./pages/HRDashboard.jsx";

const AuthCtx = createContext(null);
export const useAuth = () => useContext(AuthCtx);

export default function App() {
  const [user, setUser] = useState(undefined); // undefined = loading
  const nav = useNavigate();
  useEffect(() => { api("/api/auth/me").then(r => setUser(r.user)).catch(() => setUser(null)); }, []);
  const logout = async () => { window.speechSynthesis?.cancel(); await api("/api/auth/logout", { method: "POST" }).catch(() => {}); setUser(null); nav("/login"); };

  if (user === undefined) return <div className="wrap"><p className="hint">Loading…</p></div>;
  const home = !user ? "/login" : user.role === "hr" ? "/hr" : "/start";
  const need = (role, el) => (!user ? <Navigate to="/login" /> : user.role !== role ? <Navigate to={home} /> : el);

  return (
    <AuthCtx.Provider value={{ user, setUser, logout }}>
      <WaveBackground />
      <div className="wrap">
        <header>
          <div className="brand">
            <svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><rect width="34" height="34" rx="9" fill="var(--accent)" /><circle cx="17" cy="14" r="6" fill="var(--accent-ink)" /><path d="M7 29c2-6 6-8 10-8s8 2 10 8" fill="var(--accent-ink)" /></svg>
            <div><b>Aria</b> <span>AI interviewer</span></div>
          </div>
          {user && <div className="userbox"><span>{user.fullName}{user.role === "hr" ? " · HR" : ""}</span><button className="btn" onClick={logout}>Log out</button></div>}
        </header>
        <Suspense fallback={<p className="hint">Loading…</p>}>
        <Routes>
          <Route path="/login" element={user ? <Navigate to={home} /> : <AuthPage />} />
          <Route path="/start" element={need("candidate", <StartPage />)} />
          <Route path="/home" element={<Navigate to="/start" replace />} />
          <Route path="/interview/:id" element={need("candidate", <InterviewRoom />)} />
          <Route path="/report/:id" element={need("candidate", <ReportPage forHR={false} />)} />
          <Route path="/hr" element={need("hr", <HRDashboard />)} />
          <Route path="/hr/report/:id" element={need("hr", <ReportPage forHR />)} />
          <Route path="*" element={<Navigate to={home} />} />
        </Routes>
        </Suspense>
      </div>
    </AuthCtx.Provider>
  );
}
