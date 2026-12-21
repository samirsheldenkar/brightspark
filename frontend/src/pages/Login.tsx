import { useEffect, useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Lock, Sparkles } from "lucide-react";
import { api } from "../lib/api";

interface LoginProps {
  usernameRequired: boolean;
  onAuthenticated: () => void;
}

export function Login({ usernameRequired, onAuthenticated }: LoginProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    document.title = "Sign In | BrightSpark 11+";
  }, []);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!password.trim() || (usernameRequired && !username.trim()) || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      await api.appLogin({ username: username.trim(), password: password.trim() });
      onAuthenticated();
      const target =
        typeof (location.state as { from?: unknown } | null)?.from === "string"
          ? ((location.state as { from: string }).from || "/")
          : "/";
      navigate(target === "/login" ? "/" : target, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not sign in.");
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-stone-50 flex flex-col items-center justify-center px-4 py-10">
      <main className="w-full max-w-md rounded-3xl border border-stone-200 bg-white p-7 sm:p-9 shadow-xs space-y-6">
        <div className="flex flex-col items-center text-center space-y-3">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-400 text-slate-900 shadow-xs">
            <Sparkles className="h-7 w-7" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight text-slate-900">
              BrightSpark 11+
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Sign in to start today&apos;s practice session.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {usernameRequired && (
            <div className="space-y-1.5">
              <label htmlFor="login-username" className="block text-sm font-bold text-slate-700">
                Username
              </label>
              <input
                id="login-username"
                type="text"
                autoComplete="username"
                autoFocus
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter username"
                className="min-h-[50px] w-full rounded-2xl border-2 border-stone-300 bg-white px-4 text-base font-medium text-slate-900 placeholder:text-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-100"
              />
            </div>
          )}

          <div className="space-y-1.5">
            <label htmlFor="login-password" className="block text-sm font-bold text-slate-700">
              {usernameRequired ? "Password" : "Passcode"}
            </label>
            <div className="relative flex items-center">
              <input
                id="login-password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                autoFocus={!usernameRequired}
                required
                maxLength={128}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={usernameRequired ? "Enter password" : "Enter family passcode"}
                className="min-h-[50px] w-full rounded-2xl border-2 border-stone-300 bg-white pl-4 pr-12 text-base font-medium text-slate-900 placeholder:text-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-100"
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                aria-label={showPassword ? "Hide passcode" : "Show passcode"}
                className="absolute right-2 inline-flex h-9 w-9 items-center justify-center rounded-xl text-slate-500 hover:bg-stone-100 hover:text-slate-700"
              >
                {showPassword ? (
                  <EyeOff className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <Eye className="h-4 w-4" aria-hidden="true" />
                )}
              </button>
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="rounded-2xl border border-rose-300 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900"
            >
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting || !password.trim() || (usernameRequired && !username.trim())}
            className="inline-flex min-h-[54px] w-full items-center justify-center gap-2 rounded-2xl bg-sky-600 px-6 text-base font-extrabold text-white shadow-xs transition hover:bg-sky-700 disabled:bg-stone-300 disabled:text-stone-500"
          >
            <Lock className="h-4 w-4" aria-hidden="true" />
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>
      </main>
    </div>
  );
}
