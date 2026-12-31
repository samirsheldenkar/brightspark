import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  Check,
  CheckCircle2,
  Copy,
  Eye,
  KeyRound,
  Lock,
  LogOut,
  Pencil,
  Plus,
  RotateCcw,
  Sliders,
  Ticket,
  Trash2,
  Users,
  X,
  XCircle,
} from "lucide-react";
import { BlockRenderer } from "../components/blocks/BlockRenderer";
import { SvgBlockView } from "../components/blocks/SvgBlockView";
import { ApiError, api } from "../lib/api";
import type {
  AttemptReplayResponse,
  AvatarColor,
  ExamBoard,
  InviteDTO,
  ParentOverviewResponse,
  Subject,
} from "../types/api";

const TOKEN_STORAGE_KEY = "brightspark_parent_token";
const LEGACY_PIN_STORAGE_KEY = "brightspark_parent_pin";

const SUBJECT_TITLES: Record<Subject, string> = {
  maths: "Maths",
  english: "English",
  vr: "Verbal Reasoning",
  nvr: "Non-Verbal & Spatial",
};

const AVATAR_SWATCHES: { id: AvatarColor; label: string; bg: string }[] = [
  { id: "sky", label: "Sky", bg: "bg-sky-500 text-white" },
  { id: "emerald", label: "Emerald", bg: "bg-emerald-500 text-white" },
  { id: "amber", label: "Amber", bg: "bg-amber-400 text-slate-900" },
  { id: "violet", label: "Violet", bg: "bg-violet-500 text-white" },
  { id: "rose", label: "Rose", bg: "bg-rose-500 text-white" },
];

const AVATAR_MAP: Record<AvatarColor, string> = {
  sky: "bg-sky-500 text-white",
  emerald: "bg-emerald-500 text-white",
  amber: "bg-amber-400 text-slate-900",
  violet: "bg-violet-500 text-white",
  rose: "bg-rose-500 text-white",
};

function formatDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" }).format(
      new Date(iso)
    );
  } catch {
    return iso.slice(0, 10);
  }
}

function errorText(err: unknown, fallback: string): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

interface ParentDashboardProps {
  onLearnersChanged?: () => void;
}

export function ParentDashboard({ onLearnersChanged }: ParentDashboardProps) {
  const [token, setToken] = useState<string>(() => {
    // Older builds stored the raw PIN; never keep it around.
    sessionStorage.removeItem(LEGACY_PIN_STORAGE_KEY);
    return sessionStorage.getItem(TOKEN_STORAGE_KEY) ?? "";
  });
  const [pinInput, setPinInput] = useState("");
  const [pinError, setPinError] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);

  const [overview, setOverview] = useState<ParentOverviewResponse | null>(null);
  const [selectedLearnerId, setSelectedLearnerId] = useState<string | undefined>(undefined);
  const [loading, setLoading] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Child CRUD forms
  const [showAddChild, setShowAddChild] = useState(false);
  const [newChildName, setNewChildName] = useState("");
  const [newChildColor, setNewChildColor] = useState<AvatarColor>("emerald");
  const [savingChild, setSavingChild] = useState(false);

  const [editingChild, setEditingChild] = useState(false);
  const [editChildName, setEditChildName] = useState("");
  const [editChildColor, setEditChildColor] = useState<AvatarColor>("sky");

  // Admin invites state
  const [invites, setInvites] = useState<InviteDTO[]>([]);
  const [inviteNote, setInviteNote] = useState("");
  const [inviteMaxUses, setInviteMaxUses] = useState<number>(1);
  const [inviteExpiresDays, setInviteExpiresDays] = useState<string>("14");
  const [creatingInvite, setCreatingInvite] = useState(false);
  const [copiedCode, setCopiedCode] = useState<string | null>(null);

  // Account security forms
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [currentPin, setCurrentPin] = useState("");
  const [newPin, setNewPin] = useState("");
  const [savingCredential, setSavingCredential] = useState(false);

  // Native <dialog> refs for Replay, Reset Confirmation, and Delete Child Confirmation
  const replayDialogRef = useRef<HTMLDialogElement>(null);
  const resetDialogRef = useRef<HTMLDialogElement>(null);
  const deleteChildDialogRef = useRef<HTMLDialogElement>(null);
  const [replay, setReplay] = useState<AttemptReplayResponse | null>(null);
  const [replayLoading, setReplayLoading] = useState(false);

  const flashStatus = useCallback((msg: string) => {
    setStatusMsg(msg);
    window.setTimeout(() => setStatusMsg(null), 3000);
  }, []);

  const lock = useCallback((message: string | null) => {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken("");
    setOverview(null);
    setInvites([]);
    setPinError(message);
  }, []);

  const handleActionError = useCallback(
    (err: unknown, fallback: string) => {
      if (err instanceof ApiError && err.status === 401) {
        lock("Your parent session expired. Please enter your PIN again.");
        return;
      }
      setErrorMsg(errorText(err, fallback));
      window.setTimeout(() => setErrorMsg(null), 5000);
    },
    [lock]
  );

  const loadOverview = useCallback(
    async (activeToken: string, learnerId?: string) => {
      setLoading(true);
      try {
        const data = await api.parentOverview(activeToken, learnerId);
        setOverview(data);
        setSelectedLearnerId(data.active_learner.id);
        if (data.account.is_admin) {
          const invList = await api.listInvites(activeToken).catch(() => []);
          setInvites(invList);
        } else {
          setInvites([]);
        }
      } catch (err) {
        handleActionError(err, "Could not load the dashboard.");
      } finally {
        setLoading(false);
      }
    },
    [handleActionError]
  );

  useEffect(() => {
    document.title = "Parent Dashboard | BrightSpark 11+";
    if (token) {
      void loadOverview(token);
    }
  }, [token, loadOverview]);

  const handlePinSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setVerifying(true);
    setPinError(null);
    try {
      const res = await api.verifyPin(pinInput.trim());
      sessionStorage.setItem(TOKEN_STORAGE_KEY, res.token);
      setToken(res.token);
      setPinInput("");
    } catch (err) {
      setPinError(errorText(err, "Could not check the PIN. Please try again."));
    } finally {
      setVerifying(false);
    }
  };

  const handleLock = () => {
    const current = token;
    lock(null);
    if (current) void api.logout(current).catch(() => undefined);
  };

  const handleSwitchChild = async (learnerId: string) => {
    if (!token || learnerId === selectedLearnerId) return;
    setEditingChild(false);
    await loadOverview(token, learnerId);
  };

  const handleCreateChild = async (e: FormEvent) => {
    e.preventDefault();
    if (!token || !newChildName.trim() || savingChild) return;
    setSavingChild(true);
    try {
      const created = await api.createLearner(token, {
        name: newChildName.trim(),
        avatar_color: newChildColor,
      });
      setNewChildName("");
      setShowAddChild(false);
      await loadOverview(token, created.id);
      onLearnersChanged?.();
      flashStatus(`Added learner profile "${created.name}".`);
    } catch (err) {
      handleActionError(err, "Could not add learner profile.");
    } finally {
      setSavingChild(false);
    }
  };

  const startEditChild = () => {
    if (!overview) return;
    setEditChildName(overview.active_learner.name);
    setEditChildColor(overview.active_learner.avatar_color);
    setEditingChild(true);
  };

  const handleSaveEditChild = async (e: FormEvent) => {
    e.preventDefault();
    if (!token || !overview || !editChildName.trim() || savingChild) return;
    setSavingChild(true);
    try {
      await api.updateLearner(token, overview.active_learner.id, {
        name: editChildName.trim(),
        avatar_color: editChildColor,
      });
      setEditingChild(false);
      await loadOverview(token, overview.active_learner.id);
      onLearnersChanged?.();
      flashStatus("Profile updated.");
    } catch (err) {
      handleActionError(err, "Could not update learner profile.");
    } finally {
      setSavingChild(false);
    }
  };

  const handleConfirmDeleteChild = async () => {
    if (!token || !overview) return;
    const victim = overview.active_learner;
    try {
      const res = await api.deleteLearner(token, victim.id);
      deleteChildDialogRef.current?.close();
      setEditingChild(false);
      await loadOverview(token, res.fallback_learner_id);
      onLearnersChanged?.();
      flashStatus(`Removed profile "${victim.name}".`);
    } catch (err) {
      deleteChildDialogRef.current?.close();
      handleActionError(err, "Could not delete learner profile.");
    }
  };

  const handleOpenReplay = async (attemptId: string) => {
    if (!token) return;
    setReplay(null);
    setReplayLoading(true);
    replayDialogRef.current?.showModal();
    try {
      const data = await api.replayAttempt(token, attemptId);
      setReplay(data);
    } catch (err) {
      replayDialogRef.current?.close();
      handleActionError(err, "Could not load that attempt.");
    } finally {
      setReplayLoading(false);
    }
  };

  const handleUpdateSetting = async (
    patch: Partial<{ exam_board_focus: ExamBoard; difficulty_cap: number; daily_target: number }>
  ) => {
    if (!token || !overview) return;
    try {
      const updated = await api.updateSettings(token, {
        ...patch,
        learner_id: overview.active_learner.id,
      });
      setOverview((prev) => (prev ? { ...prev, settings: updated } : prev));
      onLearnersChanged?.();
      flashStatus("Settings saved.");
    } catch (err) {
      handleActionError(err, "Could not save settings.");
    }
  };

  const handleConfirmResetAll = async () => {
    if (!token || !overview) return;
    try {
      await api.resetMastery(token, "all", undefined, overview.active_learner.id);
      resetDialogRef.current?.close();
      await loadOverview(token, overview.active_learner.id);
      flashStatus(`Reset all mastery scores for ${overview.active_learner.name}.`);
    } catch (err) {
      resetDialogRef.current?.close();
      handleActionError(err, "Could not reset mastery.");
    }
  };

  const handleCreateInvite = async (e: FormEvent) => {
    e.preventDefault();
    if (!token || creatingInvite) return;
    setCreatingInvite(true);
    try {
      const expiresDays = inviteExpiresDays === "never" ? null : Number(inviteExpiresDays);
      const inv = await api.createInvite(token, {
        note: inviteNote.trim(),
        max_uses: inviteMaxUses,
        expires_days: expiresDays,
      });
      setInvites((prev) => [inv, ...prev]);
      setInviteNote("");
      flashStatus(`Invite code ${inv.code} created.`);
    } catch (err) {
      handleActionError(err, "Could not create invite code.");
    } finally {
      setCreatingInvite(false);
    }
  };

  const handleRevokeInvite = async (code: string) => {
    if (!token) return;
    try {
      await api.deleteInvite(token, code);
      setInvites((prev) => prev.filter((i) => i.code !== code));
      flashStatus(`Revoked invite ${code}.`);
    } catch (err) {
      handleActionError(err, "Could not revoke invite code.");
    }
  };

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    if (!token || savingCredential) return;
    setSavingCredential(true);
    try {
      await api.changePassword(token, currentPassword, newPassword.trim());
      setCurrentPassword("");
      setNewPassword("");
      flashStatus("Password updated. Other devices have been signed out.");
    } catch (err) {
      handleActionError(err, "Could not change the password.");
    } finally {
      setSavingCredential(false);
    }
  };

  const handleChangePin = async (e: FormEvent) => {
    e.preventDefault();
    if (!token || savingCredential) return;
    setSavingCredential(true);
    try {
      await api.changePin(token, currentPin, newPin.trim());
      setCurrentPin("");
      setNewPin("");
      flashStatus("Parent PIN updated.");
    } catch (err) {
      handleActionError(err, "Could not change the PIN.");
    } finally {
      setSavingCredential(false);
    }
  };
  const handleCopyInvite = async (code: string) => {
    try {
      await navigator.clipboard.writeText(code);
      setCopiedCode(code);
      window.setTimeout(() => setCopiedCode((cur) => (cur === code ? null : cur)), 2000);
    } catch {
      // Fallback ignored if clipboard unavailable
    }
  };

  // ---------------- PIN GATE ----------------
  if (!token) {
    return (
      <div className="min-h-screen bg-stone-50 flex flex-col">
        <header className="border-b border-stone-200 bg-white">
          <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-4">
            <Link
              to="/"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-xl px-3 text-sm font-bold text-slate-700 hover:bg-stone-100"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back to Home
            </Link>
            <span className="text-sm font-bold text-slate-500">Parent Area</span>
          </div>
        </header>

        <main className="flex flex-1 items-center justify-center px-4 py-12">
          <form
            onSubmit={handlePinSubmit}
            className="w-full max-w-sm rounded-3xl border border-stone-200 bg-white p-8 shadow-xs space-y-5"
          >
            <div className="flex flex-col items-center text-center space-y-2">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-900 text-white">
                <Lock className="h-6 w-6" aria-hidden="true" />
              </div>
              <h1 className="text-2xl font-extrabold text-slate-900">Parent Dashboard</h1>
              <p className="text-sm text-slate-600">
                Enter your Parent PIN to view mastery analytics and manage learner profiles.
              </p>
            </div>

            <div className="space-y-2">
              <label htmlFor="parent-pin-input" className="block text-sm font-bold text-slate-700">
                Parent PIN
              </label>
              <input
                id="parent-pin-input"
                type="password"
                inputMode="numeric"
                autoComplete="off"
                required
                value={pinInput}
                onChange={(e) => setPinInput(e.target.value)}
                placeholder="••••"
                className="min-h-[52px] w-full rounded-2xl border-2 border-stone-300 px-4 text-center text-2xl tracking-[0.4em] font-bold text-slate-900"
              />
            </div>

            {pinError && (
              <p role="alert" className="text-sm font-semibold text-rose-600">
                {pinError}
              </p>
            )}

            <button
              type="submit"
              disabled={verifying || !pinInput.trim()}
              className="min-h-[52px] w-full rounded-2xl bg-slate-900 text-base font-bold text-white transition hover:bg-slate-800 disabled:opacity-50"
            >
              {verifying ? "Checking..." : "Unlock Dashboard"}
            </button>
          </form>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50">
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              to="/"
              className="inline-flex min-h-[44px] items-center gap-2 rounded-xl px-3 text-sm font-bold text-slate-700 hover:bg-stone-100"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Home
            </Link>
            <div>
              <h1 className="text-lg sm:text-xl font-extrabold text-slate-900">
                Parent Dashboard · Year 4
              </h1>
              {overview && (
                <p className="text-xs font-semibold text-slate-500">
                  {overview.account.display_name} ({overview.account.email})
                </p>
              )}
            </div>
          </div>

          <button
            type="button"
            onClick={handleLock}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-stone-200 px-4 text-sm font-bold text-slate-700 hover:bg-stone-100"
          >
            <LogOut className="h-4 w-4" aria-hidden="true" />
            Lock
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6 space-y-8">
        {statusMsg && (
          <div
            role="status"
            aria-live="polite"
            className="rounded-2xl border border-emerald-300 bg-emerald-50 px-4 py-3 text-sm font-bold text-emerald-900"
          >
            {statusMsg}
          </div>
        )}
        {errorMsg && (
          <div
            role="alert"
            className="rounded-2xl border border-rose-300 bg-rose-50 px-4 py-3 text-sm font-bold text-rose-900"
          >
            {errorMsg}
          </div>
        )}

        {loading && !overview ? (
          <div className="py-12 text-center text-slate-500">Loading analytics...</div>
        ) : overview ? (
          <>
            {/* Child Profiles Bar */}
            <section
              aria-labelledby="children-heading"
              className="rounded-3xl border border-stone-200 bg-white p-6 shadow-xs space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Users className="h-5 w-5 text-slate-600" aria-hidden="true" />
                  <h2 id="children-heading" className="text-lg font-extrabold text-slate-900">
                    Child Profiles
                  </h2>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={startEditChild}
                    className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-stone-200 bg-white px-3.5 text-xs font-bold text-slate-700 hover:bg-stone-50"
                  >
                    <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                    Edit {overview.active_learner.name}
                  </button>
                  {overview.learners.length > 1 && (
                    <button
                      type="button"
                      onClick={() => deleteChildDialogRef.current?.showModal()}
                      className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 text-xs font-bold text-rose-800 hover:bg-rose-100"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      Remove
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setShowAddChild((v) => !v);
                      setEditingChild(false);
                    }}
                    className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-sky-600 px-3.5 text-xs font-bold text-white hover:bg-sky-700"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    Add Child
                  </button>
                </div>
              </div>

              <div className="flex flex-wrap gap-2.5" role="group" aria-label="Select child profile">
                {overview.learners.map((lr) => {
                  const active = lr.id === overview.active_learner.id;
                  const initial = (lr.name.trim()[0] || "L").toUpperCase();
                  return (
                    <button
                      key={lr.id}
                      type="button"
                      onClick={() => void handleSwitchChild(lr.id)}
                      aria-pressed={active}
                      className={`inline-flex min-h-[46px] items-center gap-2.5 rounded-2xl border-2 pl-2.5 pr-4 text-sm font-bold transition ${
                        active
                          ? "border-sky-600 bg-sky-50 text-slate-900 ring-2 ring-sky-100"
                          : "border-stone-200 bg-stone-50/70 text-slate-700 hover:border-sky-300 hover:bg-white"
                      }`}
                    >
                      <span
                        className={`inline-flex h-8 w-8 items-center justify-center rounded-xl text-xs font-extrabold ${
                          AVATAR_MAP[lr.avatar_color] ?? AVATAR_MAP.sky
                        }`}
                      >
                        {initial}
                      </span>
                      <span>{lr.name}</span>
                    </button>
                  );
                })}
              </div>

              {/* Inline Add Child Form */}
              {showAddChild && (
                <form
                  onSubmit={handleCreateChild}
                  className="rounded-2xl border border-sky-200 bg-sky-50/60 p-4 flex flex-wrap items-end gap-3"
                >
                  <div className="flex-1 min-w-[200px] space-y-1">
                    <label htmlFor="new-child-name" className="block text-xs font-bold uppercase text-slate-600">
                      Child&apos;s First Name or Nickname
                    </label>
                    <input
                      id="new-child-name"
                      type="text"
                      required
                      maxLength={60}
                      value={newChildName}
                      onChange={(e) => setNewChildName(e.target.value)}
                      placeholder="e.g. Leo"
                      className="min-h-[42px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-semibold text-slate-900"
                    />
                  </div>
                  <div className="space-y-1">
                    <span className="block text-xs font-bold uppercase text-slate-600">Colour</span>
                    <div className="flex items-center gap-1.5 min-h-[42px]">
                      {AVATAR_SWATCHES.map((sw) => (
                        <button
                          key={sw.id}
                          type="button"
                          onClick={() => setNewChildColor(sw.id)}
                          aria-label={sw.label}
                          aria-pressed={newChildColor === sw.id}
                          className={`h-7 w-7 rounded-full ${sw.bg} transition ${
                            newChildColor === sw.id
                              ? "ring-2 ring-slate-900 ring-offset-2"
                              : "opacity-75 hover:opacity-100"
                          }`}
                        />
                      ))}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="submit"
                      disabled={savingChild || !newChildName.trim()}
                      className="min-h-[42px] rounded-xl bg-sky-600 px-4 text-xs font-extrabold text-white hover:bg-sky-700 disabled:opacity-50"
                    >
                      {savingChild ? "Adding..." : "Save Child"}
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowAddChild(false)}
                      className="min-h-[42px] rounded-xl border border-stone-300 bg-white px-3 text-xs font-bold text-slate-700 hover:bg-stone-50"
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              )}

              {/* Inline Edit Child Form */}
              {editingChild && (
                <form
                  onSubmit={handleSaveEditChild}
                  className="rounded-2xl border border-stone-200 bg-stone-50 p-4 flex flex-wrap items-end gap-3"
                >
                  <div className="flex-1 min-w-[200px] space-y-1">
                    <label htmlFor="edit-child-name" className="block text-xs font-bold uppercase text-slate-600">
                      Rename Profile
                    </label>
                    <input
                      id="edit-child-name"
                      type="text"
                      required
                      maxLength={60}
                      value={editChildName}
                      onChange={(e) => setEditChildName(e.target.value)}
                      className="min-h-[42px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-semibold text-slate-900"
                    />
                  </div>
                  <div className="space-y-1">
                    <span className="block text-xs font-bold uppercase text-slate-600">Colour</span>
                    <div className="flex items-center gap-1.5 min-h-[42px]">
                      {AVATAR_SWATCHES.map((sw) => (
                        <button
                          key={sw.id}
                          type="button"
                          onClick={() => setEditChildColor(sw.id)}
                          aria-label={sw.label}
                          aria-pressed={editChildColor === sw.id}
                          className={`h-7 w-7 rounded-full ${sw.bg} transition ${
                            editChildColor === sw.id
                              ? "ring-2 ring-slate-900 ring-offset-2"
                              : "opacity-75 hover:opacity-100"
                          }`}
                        />
                      ))}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="submit"
                      disabled={savingChild || !editChildName.trim()}
                      className="min-h-[42px] rounded-xl bg-slate-900 px-4 text-xs font-extrabold text-white hover:bg-slate-800 disabled:opacity-50"
                    >
                      Save Changes
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditingChild(false)}
                      className="min-h-[42px] rounded-xl border border-stone-300 bg-white px-3 text-xs font-bold text-slate-700 hover:bg-stone-50"
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              )}
            </section>

            {/* Settings Bar */}
            <section
              aria-labelledby="settings-heading"
              className="rounded-3xl border border-stone-200 bg-white p-6 shadow-xs space-y-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Sliders className="h-5 w-5 text-slate-600" aria-hidden="true" />
                  <h2 id="settings-heading" className="text-lg font-extrabold text-slate-900">
                    Learner Controls · {overview.active_learner.name}
                  </h2>
                </div>
                <button
                  type="button"
                  onClick={() => resetDialogRef.current?.showModal()}
                  className="inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 text-xs font-bold text-rose-800 hover:bg-rose-100"
                >
                  <RotateCcw className="h-4 w-4" aria-hidden="true" />
                  Reset Mastery Progress
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
                <div className="rounded-2xl bg-stone-50 p-3.5">
                  <span className="block text-xs font-bold uppercase text-slate-500">Year Band</span>
                  <div className="mt-1.5 flex items-center gap-2">
                    <span className="rounded-lg bg-slate-900 px-3 py-1 text-xs font-bold text-white">
                      Year 4
                    </span>
                    <span className="text-xs font-semibold text-slate-400">Y5/Y6 Phase 2–3</span>
                  </div>
                </div>

                <div className="rounded-2xl bg-stone-50 p-3.5">
                  <label htmlFor="exam-board-select" className="block text-xs font-bold uppercase text-slate-500">
                    Exam Board Focus
                  </label>
                  <select
                    id="exam-board-select"
                    value={overview.settings.exam_board_focus}
                    onChange={(e) =>
                      void handleUpdateSetting({ exam_board_focus: e.target.value as ExamBoard })
                    }
                    className="mt-1.5 min-h-[40px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-bold text-slate-800"
                  >
                    <option value="GL">GL Assessment</option>
                    <option value="ISEB">ISEB Common Pre-Test</option>
                    <option value="mixed">Mixed</option>
                  </select>
                </div>

                <div className="rounded-2xl bg-stone-50 p-3.5">
                  <label htmlFor="difficulty-cap-select" className="block text-xs font-bold uppercase text-slate-500">
                    Max Difficulty Level
                  </label>
                  <select
                    id="difficulty-cap-select"
                    value={overview.settings.difficulty_cap}
                    onChange={(e) =>
                      void handleUpdateSetting({ difficulty_cap: Number(e.target.value) })
                    }
                    className="mt-1.5 min-h-[40px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-bold text-slate-800"
                  >
                    <option value={1}>Level 1 (Foundation)</option>
                    <option value={2}>Level 2 (Core Year 4)</option>
                    <option value={3}>Level 3 (Stretch)</option>
                  </select>
                </div>

                <div className="rounded-2xl bg-stone-50 p-3.5">
                  <label htmlFor="daily-target-select" className="block text-xs font-bold uppercase text-slate-500">
                    Daily Question Target
                  </label>
                  <select
                    id="daily-target-select"
                    value={overview.settings.daily_target}
                    onChange={(e) =>
                      void handleUpdateSetting({ daily_target: Number(e.target.value) })
                    }
                    className="mt-1.5 min-h-[40px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-bold text-slate-800"
                  >
                    <option value={10}>10 questions</option>
                    <option value={15}>15 questions</option>
                    <option value={20}>20 questions</option>
                    <option value={30}>30 questions</option>
                  </select>
                </div>
              </div>
            </section>

            {/* Pacing & Recurring Mistakes */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <section
                aria-labelledby="pacing-heading"
                className="lg:col-span-7 rounded-3xl border border-stone-200 bg-white p-6 shadow-xs space-y-4"
              >
                <h2 id="pacing-heading" className="text-lg font-extrabold text-slate-900">
                  Subject Pacing &amp; Accuracy
                </h2>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {overview.subject_pacing.map((sp) => (
                    <div key={sp.subject} className="rounded-2xl border border-stone-100 bg-stone-50 p-4 space-y-1">
                      <div className="text-xs font-bold uppercase text-slate-500">
                        {SUBJECT_TITLES[sp.subject]}
                      </div>
                      <div className="text-2xl font-extrabold text-slate-900">
                        {sp.attempts_count > 0 ? `${sp.accuracy_pct}%` : "—"}
                      </div>
                      <div className="text-xs text-slate-600">
                        {sp.attempts_count > 0
                          ? `${(sp.avg_time_ms / 1000).toFixed(1)}s avg · ${sp.attempts_count} tries`
                          : "No attempts yet"}
                      </div>
                    </div>
                  ))}
                </div>
              </section>

              <section
                aria-labelledby="mistakes-heading"
                className="lg:col-span-5 rounded-3xl border border-stone-200 bg-white p-6 shadow-xs space-y-4"
              >
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-5 w-5 text-amber-600" aria-hidden="true" />
                  <h2 id="mistakes-heading" className="text-lg font-extrabold text-slate-900">
                    Top Recurring Mistakes (14 days)
                  </h2>
                </div>
                {overview.top_mistakes.length === 0 ? (
                  <p className="text-sm text-slate-500">
                    No recurring mistake patterns recorded yet. Completed sessions will populate insights here.
                  </p>
                ) : (
                  <ul className="space-y-2.5">
                    {overview.top_mistakes.map((m) => (
                      <li
                        key={m.distractor_tag}
                        className="flex items-start justify-between gap-3 rounded-2xl bg-amber-50/70 px-4 py-3 text-sm"
                      >
                        <span className="font-medium text-slate-800">{m.label}</span>
                        <span className="shrink-0 rounded-full bg-amber-200 px-2.5 py-0.5 text-xs font-extrabold text-amber-950">
                          {m.count}×
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>

            {/* Mastery Heatmap */}
            <section
              aria-labelledby="mastery-heading"
              className="rounded-3xl border border-stone-200 bg-white p-6 shadow-xs space-y-6"
            >
              <h2 id="mastery-heading" className="text-lg font-extrabold text-slate-900">
                Year 4 Skill Mastery Heatmap ({overview.skills.length} Skills)
              </h2>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {(["maths", "english", "vr", "nvr"] as Subject[]).map((subj) => {
                  const group = overview.skills.filter((s) => s.subject === subj);
                  return (
                    <div key={subj} className="space-y-3">
                      <h3 className="text-sm font-extrabold uppercase tracking-wider text-slate-500">
                        {SUBJECT_TITLES[subj]}
                      </h3>
                      <div className="space-y-2.5">
                        {group.map((sk) => {
                          const pct = Math.round(sk.mastery_score * 100);
                          const barColor =
                            pct >= 75
                              ? "bg-emerald-500"
                              : pct >= 45
                              ? "bg-sky-500"
                              : "bg-amber-400";
                          return (
                            <div
                              key={sk.id}
                              className="rounded-2xl border border-stone-100 bg-stone-50/60 p-3 space-y-1.5"
                            >
                              <div className="flex items-center justify-between gap-2 text-sm">
                                <span className="font-bold text-slate-800">{sk.title}</span>
                                <span className="text-xs font-bold text-slate-600">
                                  {pct}% · Review {formatDate(sk.next_review_at)}
                                </span>
                              </div>
                              <div className="h-2 w-full overflow-hidden rounded-full bg-stone-200">
                                <div
                                  className={`h-full rounded-full ${barColor}`}
                                  style={{ width: `${pct}%` }}
                                />
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>

            {/* Clickable Attempt History */}
            <section
              aria-labelledby="history-heading"
              className="rounded-3xl border border-stone-200 bg-white p-6 shadow-xs space-y-4"
            >
              <h2 id="history-heading" className="text-lg font-extrabold text-slate-900">
                Recent Attempts · {overview.active_learner.name} (Click to Replay)
              </h2>
              {overview.recent_attempts.length === 0 ? (
                <p className="text-sm text-slate-500">No questions answered yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <caption className="sr-only">Recent learner attempts</caption>
                    <thead>
                      <tr className="border-b border-stone-200 text-xs font-bold uppercase text-slate-500">
                        <th scope="col" className="pb-3 pr-4">Result</th>
                        <th scope="col" className="pb-3 pr-4">Skill</th>
                        <th scope="col" className="pb-3 pr-4">Response</th>
                        <th scope="col" className="pb-3 pr-4">Mistake Note</th>
                        <th scope="col" className="pb-3 text-right">Replay</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-stone-100">
                      {overview.recent_attempts.map((a) => (
                        <tr key={a.id} className="hover:bg-stone-50/80">
                          <td className="py-3 pr-4">
                            {a.is_correct ? (
                              <span className="inline-flex items-center gap-1 font-bold text-emerald-700">
                                <CheckCircle2 className="h-4 w-4" aria-hidden="true" /> Correct
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 font-bold text-rose-600">
                                <XCircle className="h-4 w-4" aria-hidden="true" /> Missed
                              </span>
                            )}
                          </td>
                          <td className="py-3 pr-4 font-semibold text-slate-800">{a.skill_title}</td>
                          <td className="py-3 pr-4 font-mono text-xs text-slate-700">
                            {a.learner_response}
                            {!a.is_correct && a.correct_answer && (
                              <span className="text-slate-400"> (ans: {a.correct_answer})</span>
                            )}
                          </td>
                          <td className="py-3 pr-4 text-xs text-slate-600">
                            {a.distractor_label ?? "—"}
                          </td>
                          <td className="py-3 text-right">
                            <button
                              type="button"
                              onClick={() => void handleOpenReplay(a.id)}
                              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-stone-200 bg-white px-3 text-xs font-bold text-slate-700 hover:bg-stone-100"
                            >
                              <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                              Replay
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Account Security: change password and Parent PIN */}
            <section
              aria-labelledby="security-heading"
              className="rounded-3xl border border-stone-200 bg-white p-6 shadow-xs space-y-5"
            >
              <div className="flex items-center gap-2">
                <KeyRound className="h-5 w-5 text-slate-600" aria-hidden="true" />
                <div>
                  <h2 id="security-heading" className="text-lg font-extrabold text-slate-900">
                    Account Security
                  </h2>
                  <p className="text-xs text-slate-500">
                    {overview.account.is_admin
                      ? "The admin sign-in password and Parent PIN are set in the server's .env file (APP_PASSWORD and PARENT_PIN)."
                      : "Changing your password signs out your other devices. Changing your PIN locks the Parent Dashboard on other devices."}
                  </p>
                </div>
              </div>

              {!overview.account.is_admin && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <form
                    onSubmit={handleChangePassword}
                    className="rounded-2xl border border-stone-200 bg-stone-50/70 p-4 space-y-3"
                  >
                    <h3 className="text-sm font-extrabold text-slate-800">Change sign-in password</h3>
                    <div className="space-y-1">
                      <label htmlFor="current-password" className="block text-xs font-bold uppercase text-slate-600">
                        Current password
                      </label>
                      <input
                        id="current-password"
                        type="password"
                        autoComplete="current-password"
                        required
                        maxLength={128}
                        value={currentPassword}
                        onChange={(e) => setCurrentPassword(e.target.value)}
                        className="min-h-[42px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-semibold text-slate-900"
                      />
                    </div>
                    <div className="space-y-1">
                      <label htmlFor="new-password" className="block text-xs font-bold uppercase text-slate-600">
                        New password (6+ characters)
                      </label>
                      <input
                        id="new-password"
                        type="password"
                        autoComplete="new-password"
                        required
                        minLength={6}
                        maxLength={128}
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        className="min-h-[42px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-semibold text-slate-900"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={savingCredential || !currentPassword || newPassword.trim().length < 6}
                      className="min-h-[42px] rounded-xl bg-slate-900 px-4 text-xs font-extrabold text-white hover:bg-slate-800 disabled:opacity-50"
                    >
                      Update Password
                    </button>
                  </form>

                  <form
                    onSubmit={handleChangePin}
                    className="rounded-2xl border border-stone-200 bg-stone-50/70 p-4 space-y-3"
                  >
                    <h3 className="text-sm font-extrabold text-slate-800">Change Parent PIN</h3>
                    <div className="space-y-1">
                      <label htmlFor="current-pin" className="block text-xs font-bold uppercase text-slate-600">
                        Current PIN
                      </label>
                      <input
                        id="current-pin"
                        type="password"
                        inputMode="numeric"
                        autoComplete="off"
                        required
                        maxLength={64}
                        value={currentPin}
                        onChange={(e) => setCurrentPin(e.target.value)}
                        className="min-h-[42px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-semibold text-slate-900"
                      />
                    </div>
                    <div className="space-y-1">
                      <label htmlFor="new-pin" className="block text-xs font-bold uppercase text-slate-600">
                        New PIN (4+ characters)
                      </label>
                      <input
                        id="new-pin"
                        type="password"
                        inputMode="numeric"
                        autoComplete="off"
                        required
                        minLength={4}
                        maxLength={64}
                        value={newPin}
                        onChange={(e) => setNewPin(e.target.value)}
                        className="min-h-[42px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-semibold text-slate-900"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={savingCredential || !currentPin || newPin.trim().length < 4}
                      className="min-h-[42px] rounded-xl bg-slate-900 px-4 text-xs font-extrabold text-white hover:bg-slate-800 disabled:opacity-50"
                    >
                      Update PIN
                    </button>
                  </form>
                </div>
              )}
            </section>
            {/* Admin-only Family Invite Codes */}
            {overview.account.is_admin && (
              <section
                aria-labelledby="invites-heading"
                className="rounded-3xl border border-stone-200 bg-white p-6 shadow-xs space-y-5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Ticket className="h-5 w-5 text-sky-600" aria-hidden="true" />
                    <div>
                      <h2 id="invites-heading" className="text-lg font-extrabold text-slate-900">
                        Family Invite Codes (Admin)
                      </h2>
                      <p className="text-xs text-slate-500">
                        Share a private invite code so another family can create their own isolated account.
                      </p>
                    </div>
                  </div>
                </div>

                <form
                  onSubmit={handleCreateInvite}
                  className="rounded-2xl border border-stone-200 bg-stone-50/70 p-4 flex flex-wrap items-end gap-3"
                >
                  <div className="flex-1 min-w-[200px] space-y-1">
                    <label htmlFor="invite-note" className="block text-xs font-bold uppercase text-slate-500">
                      Label / Note (optional)
                    </label>
                    <input
                      id="invite-note"
                      type="text"
                      maxLength={120}
                      value={inviteNote}
                      onChange={(e) => setInviteNote(e.target.value)}
                      placeholder="e.g. Sarah's family"
                      className="min-h-[42px] w-full rounded-xl border border-stone-300 bg-white px-3 text-sm font-medium text-slate-900"
                    />
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="invite-uses" className="block text-xs font-bold uppercase text-slate-500">
                      Max Uses
                    </label>
                    <select
                      id="invite-uses"
                      value={inviteMaxUses}
                      onChange={(e) => setInviteMaxUses(Number(e.target.value))}
                      className="min-h-[42px] rounded-xl border border-stone-300 bg-white px-3 text-sm font-bold text-slate-800"
                    >
                      <option value={1}>1 family</option>
                      <option value={3}>3 families</option>
                      <option value={5}>5 families</option>
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="invite-expires" className="block text-xs font-bold uppercase text-slate-500">
                      Expires
                    </label>
                    <select
                      id="invite-expires"
                      value={inviteExpiresDays}
                      onChange={(e) => setInviteExpiresDays(e.target.value)}
                      className="min-h-[42px] rounded-xl border border-stone-300 bg-white px-3 text-sm font-bold text-slate-800"
                    >
                      <option value="7">In 7 days</option>
                      <option value="14">In 14 days</option>
                      <option value="30">In 30 days</option>
                      <option value="never">Never</option>
                    </select>
                  </div>
                  <button
                    type="submit"
                    disabled={creatingInvite}
                    className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl bg-slate-900 px-4 text-xs font-extrabold text-white hover:bg-slate-800 disabled:opacity-50"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    {creatingInvite ? "Generating..." : "Generate Invite"}
                  </button>
                </form>

                {invites.length === 0 ? (
                  <p className="text-sm text-slate-500">
                    No invite codes generated yet. Create one above to invite another family.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {invites.map((inv) => {
                      const statusLabel = inv.is_active
                        ? "Active"
                        : inv.uses_count >= inv.max_uses
                        ? "Used"
                        : "Expired";
                      const statusBadge = inv.is_active
                        ? "bg-emerald-100 text-emerald-900"
                        : inv.uses_count >= inv.max_uses
                        ? "bg-stone-200 text-slate-700"
                        : "bg-rose-100 text-rose-900";
                      return (
                        <div
                          key={inv.code}
                          className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-stone-200 bg-white px-4 py-3"
                        >
                          <div className="flex flex-wrap items-center gap-3">
                            <code className="rounded-lg bg-stone-100 px-2.5 py-1 font-mono text-sm font-extrabold text-slate-900">
                              {inv.code}
                            </code>
                            <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${statusBadge}`}>
                              {statusLabel}
                            </span>
                            <span className="text-xs font-semibold text-slate-600">
                              {inv.uses_count}/{inv.max_uses} used
                              {inv.expires_at ? ` · expires ${formatDate(inv.expires_at)}` : " · no expiry"}
                            </span>
                            {inv.note && (
                              <span className="text-xs text-slate-500">— {inv.note}</span>
                            )}
                          </div>
                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              onClick={() => void handleCopyInvite(inv.code)}
                              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-xl border border-stone-200 bg-stone-50 px-3 text-xs font-bold text-slate-700 hover:bg-stone-100"
                            >
                              {copiedCode === inv.code ? (
                                <>
                                  <Check className="h-3.5 w-3.5 text-emerald-600" aria-hidden="true" />
                                  Copied
                                </>
                              ) : (
                                <>
                                  <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                                  Copy
                                </>
                              )}
                            </button>
                            <button
                              type="button"
                              onClick={() => void handleRevokeInvite(inv.code)}
                              className="inline-flex min-h-[36px] items-center gap-1 rounded-xl border border-rose-200 bg-rose-50 px-3 text-xs font-bold text-rose-800 hover:bg-rose-100"
                            >
                              <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                              Revoke
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>
            )}
          </>
        ) : null}
      </main>

      {/* Native Modal <dialog>: Visual Mistake Replay */}
      <dialog
        ref={replayDialogRef}
        aria-labelledby="replay-dialog-title"
        {...({ closedby: "any" } as Record<string, string>)}
        className="m-auto w-[min(94vw,760px)] max-h-[88vh] overflow-y-auto rounded-3xl border border-stone-200 bg-white p-0 shadow-2xl"
      >
        <div className="sticky top-0 flex items-center justify-between border-b border-stone-200 bg-white px-6 py-4">
          <h1 id="replay-dialog-title" className="text-lg font-extrabold text-slate-900">
            {replay ? `Attempt Replay: ${replay.skill_title}` : "Loading Replay..."}
          </h1>
          <form method="dialog">
            <button
              type="submit"
              aria-label="Close replay"
              className="inline-flex h-10 w-10 items-center justify-center rounded-xl text-slate-600 hover:bg-stone-100"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </form>
        </div>

        <div className="p-6 space-y-5">
          {replayLoading || !replay ? (
            <p className="text-sm text-slate-500">Loading saved question snapshot...</p>
          ) : (
            <>
              <div className="flex flex-wrap gap-2 text-xs font-bold">
                <span
                  className={`rounded-full px-3 py-1 ${
                    replay.is_correct
                      ? "bg-emerald-100 text-emerald-900"
                      : "bg-rose-100 text-rose-900"
                  }`}
                >
                  Learner answered: {replay.learner_response}
                </span>
                <span className="rounded-full bg-emerald-100 px-3 py-1 text-emerald-900">
                  Correct answer: {replay.question.answer}
                </span>
                <span className="rounded-full bg-stone-100 px-3 py-1 text-slate-700">
                  Level {replay.difficulty} · {(replay.time_ms / 1000).toFixed(1)}s ·{" "}
                  {replay.hints_used} hint(s)
                </span>
                {typeof replay.question.metadata?.stretch_year === "string" && (
                  <span className="rounded-full bg-indigo-100 px-3 py-1 text-indigo-900">
                    {replay.question.metadata.stretch_year.replace("Y", "Year ")} Stretch
                  </span>
                )}
              </div>

              {replay.distractor_label && (
                <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950">
                  <strong>Diagnostic note:</strong> {replay.distractor_label}
                </div>
              )}

              <BlockRenderer blocks={replay.question.prompt} />

              {replay.question.options.length > 0 && (
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                  {replay.question.options.map((opt) => {
                    const isAns = opt.id === replay.question.answer;
                    const isPicked = opt.id === replay.learner_response;
                    return (
                      <div
                        key={opt.id}
                        className={`rounded-2xl border-2 p-3 flex flex-col items-center gap-2 ${
                          isAns
                            ? "border-emerald-500 bg-emerald-50"
                            : isPicked
                            ? "border-rose-400 bg-rose-50"
                            : "border-stone-200 bg-stone-50"
                        }`}
                      >
                        <span className="text-xs font-extrabold">{opt.id}</span>
                        {opt.content.type === "svg" ? (
                          <SvgBlockView block={opt.content} compact />
                        ) : (
                          <span className="text-xs text-center">{opt.content.content}</span>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}

              {replay.question.explanation && (
                <div className="rounded-2xl bg-stone-100 p-4 text-sm text-slate-800">
                  <strong>Explanation:</strong> {replay.question.explanation}
                </div>
              )}
            </>
          )}
        </div>
      </dialog>

      {/* Native Modal <dialog>: Reset Confirmation */}
      <dialog
        ref={resetDialogRef}
        aria-labelledby="reset-dialog-title"
        className="m-auto w-[min(92vw,420px)] rounded-3xl border border-stone-200 bg-white p-6 shadow-2xl space-y-4"
      >
        <h1 id="reset-dialog-title" className="text-xl font-extrabold text-slate-900">
          Reset all mastery progress for {overview?.active_learner.name ?? "this learner"}?
        </h1>
        <p className="text-sm text-slate-600">
          This resets every Year 4 skill for {overview?.active_learner.name ?? "this learner"} back to
          its starting baseline (30%) and clears streaks. Past attempt history remains available for
          review.
        </p>
        <div className="flex justify-end gap-3 pt-2">
          <form method="dialog">
            <button
              type="submit"
              autoFocus
              className="min-h-[46px] rounded-2xl border border-stone-300 bg-white px-5 text-sm font-bold text-slate-800 hover:bg-stone-50"
            >
              Cancel
            </button>
          </form>
          <button
            type="button"
            onClick={() => void handleConfirmResetAll()}
            className="min-h-[46px] rounded-2xl bg-rose-600 px-5 text-sm font-bold text-white hover:bg-rose-700"
          >
            Reset All
          </button>
        </div>
      </dialog>

      {/* Native Modal <dialog>: Delete Child Profile Confirmation */}
      <dialog
        ref={deleteChildDialogRef}
        aria-labelledby="delete-child-dialog-title"
        className="m-auto w-[min(92vw,420px)] rounded-3xl border border-stone-200 bg-white p-6 shadow-2xl space-y-4"
      >
        <h1 id="delete-child-dialog-title" className="text-xl font-extrabold text-slate-900">
          Remove {overview?.active_learner.name ?? "this learner"}?
        </h1>
        <p className="text-sm text-slate-600">
          This permanently deletes {overview?.active_learner.name ?? "this learner"}&apos;s practice
          sessions, attempts, and skill mastery data. Other children in your family are unaffected.
        </p>
        <div className="flex justify-end gap-3 pt-2">
          <form method="dialog">
            <button
              type="submit"
              autoFocus
              className="min-h-[46px] rounded-2xl border border-stone-300 bg-white px-5 text-sm font-bold text-slate-800 hover:bg-stone-50"
            >
              Cancel
            </button>
          </form>
          <button
            type="button"
            onClick={() => void handleConfirmDeleteChild()}
            className="min-h-[46px] rounded-2xl bg-rose-600 px-5 text-sm font-bold text-white hover:bg-rose-700"
          >
            Remove Profile
          </button>
        </div>
      </dialog>
    </div>
  );
}
