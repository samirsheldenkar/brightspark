import { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./lib/api";
import { Home } from "./pages/Home";
import { Login } from "./pages/Login";
import { ParentDashboard } from "./pages/ParentDashboard";
import { Practice } from "./pages/Practice";

function AppRoutes() {
  const location = useLocation();
  const [authChecked, setAuthChecked] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);
  const [usernameRequired, setUsernameRequired] = useState(false);

  const refreshStatus = useCallback(async () => {
    try {
      const status = await api.authStatus();
      setAuthenticated(status.authenticated);
      setUsernameRequired(status.username_required);
    } catch {
      setAuthenticated(false);
    } finally {
      setAuthChecked(true);
    }
  }, []);

  useEffect(() => {
    void refreshStatus();
  }, [refreshStatus]);

  useEffect(() => {
    const onUnauth = () => setAuthenticated(false);
    window.addEventListener("brightspark:unauthenticated", onUnauth);
    return () => window.removeEventListener("brightspark:unauthenticated", onUnauth);
  }, []);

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
              onAuthenticated={() => setAuthenticated(true)}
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
      <Route path="/" element={<Home onSignOut={() => setAuthenticated(false)} />} />
      <Route path="/practice/:sessionId" element={<Practice />} />
      <Route path="/parent" element={<ParentDashboard />} />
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
