import { useEffect, useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Lock, Sparkles, Ticket, UserPlus } from "lucide-react";
import { api } from "../lib/api";
import type { AvatarColor, LoginResponse } from "../types/api";

interface LoginProps {
  usernameRequired: boolean;
  onAuthenticated: (res: LoginResponse) => void;
}

const AVATAR_SWATCHES: { id: AvatarColor; label: string; bg: string }[] = [
  { id: "sky", label: "Sky", bg: "bg-sky-500" },
  { id: "emerald", label: "Emerald", bg: "bg-emerald-500" },
  { id: "amber", label: "Amber", bg: "bg-amber-400" },
  { id: "violet", label: "Violet", bg: "bg-violet-500" },
  { id: "rose", label: "Rose", bg: "bg-rose-500" },
];

export function Login({ usernameRequired, onAuthenticated }: LoginProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState<"signin" | "register">("signin");

  // Sign-in state
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  // Registration (invite code) state
  const [inviteCode, setInviteCode] = useState("");
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [parentPin, setParentPin] = useState("");
  const [learnerName, setLearnerName] = useState("");
  const [avatarColor, setAvatarColor] = useState<AvatarColor>("sky");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    document.title = mode === "signin" ? "Sign In | BrightSpark 11+" : "Join with Invite | BrightSpark 11+";
  }, [mode]);

  const finishAuth = (res: LoginResponse) => {
    onAuthenticated(res);
    const target =
      typeof (location.state as { from?: unknown } | null)?.from === "string"
        ? ((location.state as { from: string }).from || "/")
        : "/";
    navigate(target === "/login" ? "/" : target, { replace: true });
  };

  const handleSignIn = async (e: FormEvent) => {
    e.preventDefault();
    if (!password.trim() || (usernameRequired && !identifier.trim()) || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.appLogin({
        email: identifier.trim(),
        username: identifier.trim(),
        password: password.trim(),
      });
      finishAuth(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not sign in.");
      setSubmitting(false);
    }
  };

  const handleRegister = async (e: FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.appRegister({
        invite_code: inviteCode.trim().toUpperCase(),
        email: email.trim(),
        display_name: displayName.trim() || "Family Account",
        password: regPassword.trim(),
        parent_pin: parentPin.trim(),
        learner_name: learnerName.trim() || "Learner 1",
        avatar_color: avatarColor,
      });
      finishAuth(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create account.");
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
              {mode === "signin"
                ? "Sign in to start today's practice session."
                : "Create your family account with an invite code."}
            </p>
          </div>
        </div>

        {/* Mode switcher */}
        <div
          role="group"
          aria-label="Authentication mode"
          className="grid grid-cols-2 gap-1.5 rounded-2xl bg-stone-100 p-1.5"
        >
          <button
            type="button"
            aria-pressed={mode === "signin"}
            onClick={() => {
              setMode("signin");
              setError(null);
            }}
            className={`min-h-[42px] rounded-xl text-sm font-bold transition ${
              mode === "signin"
                ? "bg-white text-slate-900 shadow-xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            aria-pressed={mode === "register"}
            onClick={() => {
              setMode("register");
              setError(null);
            }}
            className={`inline-flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl text-sm font-bold transition ${
              mode === "register"
                ? "bg-white text-slate-900 shadow-xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <Ticket className="h-4 w-4" aria-hidden="true" />
            Invite Code
          </button>
        </div>

        {mode === "signin" ? (
          <form onSubmit={handleSignIn} className="space-y-4">
            {usernameRequired && (
              <div className="space-y-1.5">
                <label htmlFor="login-identifier" className="block text-sm font-bold text-slate-700">
                  Email or Username
                </label>
                <input
                  id="login-identifier"
                  type="text"
                  autoComplete="username"
                  autoFocus
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="parent@example.com"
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
              disabled={submitting || !password.trim() || (usernameRequired && !identifier.trim())}
              className="inline-flex min-h-[54px] w-full items-center justify-center gap-2 rounded-2xl bg-sky-600 px-6 text-base font-extrabold text-white shadow-xs transition hover:bg-sky-700 disabled:bg-stone-300 disabled:text-stone-500"
            >
              <Lock className="h-4 w-4" aria-hidden="true" />
              {submitting ? "Signing in..." : "Sign In"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleRegister} className="space-y-3.5">
            <div className="space-y-1">
              <label htmlFor="reg-invite" className="block text-xs font-bold uppercase text-slate-600">
                Invite Code
              </label>
              <input
                id="reg-invite"
                type="text"
                autoFocus
                required
                value={inviteCode}
                onChange={(e) => setInviteCode(e.target.value.toUpperCase())}
                placeholder="SPARK-XXXX-XXXX"
                className="min-h-[46px] w-full rounded-2xl border-2 border-stone-300 bg-white px-4 font-mono text-sm font-bold tracking-wider text-slate-900 placeholder:font-sans placeholder:tracking-normal placeholder:font-normal placeholder:text-slate-400 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-100"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="space-y-1">
                <label htmlFor="reg-email" className="block text-xs font-bold uppercase text-slate-600">
                  Parent Email
                </label>
                <input
                  id="reg-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="parent@example.com"
                  className="min-h-[46px] w-full rounded-2xl border-2 border-stone-300 bg-white px-3.5 text-sm font-medium text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-100"
                />
              </div>

              <div className="space-y-1">
                <label htmlFor="reg-family" className="block text-xs font-bold uppercase text-slate-600">
                  Family Name
                </label>
                <input
                  id="reg-family"
                  type="text"
                  autoComplete="organization"
                  required
                  maxLength={80}
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="e.g. Patel Family"
                  className="min-h-[46px] w-full rounded-2xl border-2 border-stone-300 bg-white px-3.5 text-sm font-medium text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-100"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="space-y-1">
                <label htmlFor="reg-password" className="block text-xs font-bold uppercase text-slate-600">
                  Sign-In Password
                </label>
                <input
                  id="reg-password"
                  type="password"
                  autoComplete="new-password"
                  required
                  minLength={6}
                  maxLength={128}
                  value={regPassword}
                  onChange={(e) => setRegPassword(e.target.value)}
                  placeholder="6+ characters"
                  className="min-h-[46px] w-full rounded-2xl border-2 border-stone-300 bg-white px-3.5 text-sm font-medium text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-100"
                />
              </div>

              <div className="space-y-1">
                <label htmlFor="reg-pin" className="block text-xs font-bold uppercase text-slate-600">
                  Parent Dashboard PIN
                </label>
                <input
                  id="reg-pin"
                  type="password"
                  inputMode="numeric"
                  autoComplete="off"
                  required
                  minLength={4}
                  maxLength={64}
                  value={parentPin}
                  onChange={(e) => setParentPin(e.target.value)}
                  placeholder="4–6 digits"
                  className="min-h-[46px] w-full rounded-2xl border-2 border-stone-300 bg-white px-3.5 text-sm font-medium text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-100"
                />
              </div>
            </div>

            <div className="rounded-2xl border border-stone-200 bg-stone-50/70 p-3.5 space-y-2.5">
              <div className="space-y-1">
                <label htmlFor="reg-learner" className="block text-xs font-bold uppercase text-slate-600">
                  First Child&apos;s First Name or Nickname
                </label>
                <input
                  id="reg-learner"
                  type="text"
                  required
                  maxLength={60}
                  value={learnerName}
                  onChange={(e) => setLearnerName(e.target.value)}
                  placeholder="e.g. Maya (you can add siblings later)"
                  className="min-h-[44px] w-full rounded-xl border-2 border-stone-300 bg-white px-3.5 text-sm font-medium text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-100"
                />
              </div>
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-slate-600">Profile Colour</span>
                <div className="flex items-center gap-2" role="group" aria-label="Profile colour">
                  {AVATAR_SWATCHES.map((sw) => (
                    <button
                      key={sw.id}
                      type="button"
                      onClick={() => setAvatarColor(sw.id)}
                      aria-label={sw.label}
                      aria-pressed={avatarColor === sw.id}
                      className={`h-7 w-7 rounded-full ${sw.bg} transition ${
                        avatarColor === sw.id ? "ring-2 ring-slate-900 ring-offset-2" : "opacity-75 hover:opacity-100"
                      }`}
                    />
                  ))}
                </div>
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
              disabled={submitting}
              className="inline-flex min-h-[52px] w-full items-center justify-center gap-2 rounded-2xl bg-sky-600 px-6 text-base font-extrabold text-white shadow-xs transition hover:bg-sky-700 disabled:bg-stone-300 disabled:text-stone-500"
            >
              <UserPlus className="h-4 w-4" aria-hidden="true" />
              {submitting ? "Creating account..." : "Create Family Account"}
            </button>
          </form>
        )}
      </main>
    </div>
  );
}
