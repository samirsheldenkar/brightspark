import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./lib/api";
import { Home } from "./pages/Home";
import { Login } from "./pages/Login";
import { ParentDashboard } from "./pages/ParentDashboard";
import { Practice } from "./pages/Practice";
import type { AccountDTO, LearnerDTO, LoginResponse } from "./types/api";

function AppRoutes() {
  const location = useLocation();
  const [authChecked, setAuthChecked] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);
  const [usernameRequired, setUsernameRequired] = useState(false);
  const [account, setAccount] = useState<AccountDTO | null>(null);
  const [learners, setLearners] = useState<LearnerDTO[]>([]);
  const [activeLearnerId, setActiveLearnerId] = useState<string | null>(null);

  const refreshStatus = useCallback(async () => {
    try {
      const status = await api.authStatus();
      setAuthenticated(status.authenticated);
      setUsernameRequired(status.username_required);
      setAccount(status.account ?? null);
      setLearners(status.learners ?? []);
      setActiveLearnerId(status.active_learner_id ?? null);
    } catch {
      setAuthenticated(false);
      setAccount(null);
      setLearners([]);
      setActiveLearnerId(null);
    } finally {
      setAuthChecked(true);
    }
  }, []);

  useEffect(() => {
    void refreshStatus();
  }, [refreshStatus]);

  useEffect(() => {
    const onUnauth = () => {
      setAuthenticated(false);
      setAccount(null);
      setLearners([]);
      setActiveLearnerId(null);
      sessionStorage.removeItem("brightspark_parent_token");
    };
    window.addEventListener("brightspark:unauthenticated", onUnauth);
    return () => window.removeEventListener("brightspark:unauthenticated", onUnauth);
  }, []);

  const handleAuthenticated = useCallback((res: LoginResponse) => {
    setAuthenticated(true);
    setAccount(res.account ?? null);
    setLearners(res.learners ?? []);
    setActiveLearnerId(res.active_learner_id ?? res.learners?.[0]?.id ?? null);
  }, []);

  const handleSelectLearner = useCallback(async (learnerId: string) => {
    const selected = await api.selectLearner(learnerId);
    setActiveLearnerId(selected.id);
    setLearners((prev) => prev.map((lr) => (lr.id === selected.id ? selected : lr)));
  }, []);

  const handleSignOut = useCallback(() => {
    sessionStorage.removeItem("brightspark_parent_token");
    setAuthenticated(false);
    setAccount(null);
    setLearners([]);
    setActiveLearnerId(null);
    void refreshStatus();
  }, [refreshStatus]);

  if (!authChecked) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-stone-50 text-sm font-semibold text-slate-500">
        Loading BrightSpark 11+...
      </div>
    );
  }

  if (!authenticated) {
    return (
      <Routes>
        <Route
          path="/login"
          element={
            <Login
              usernameRequired={usernameRequired}
              onAuthenticated={handleAuthenticated}
            />
          }
        />
        <Route
          path="*"
          element={
            <Navigate
              to="/login"
              replace
              state={{ from: location.pathname + location.search }}
            />
          }
        />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route
        path="/"
        element={
          <Home
            account={account}
            learners={learners}
            activeLearnerId={activeLearnerId}
            onSelectLearner={handleSelectLearner}
            onSignOut={handleSignOut}
          />
        }
      />
      <Route path="/practice/:sessionId" element={<Practice />} />
      <Route
        path="/parent"
        element={<ParentDashboard onLearnersChanged={refreshStatus} />}
      />
      <Route path="/login" element={<Navigate to="/" replace />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}

export default App;
