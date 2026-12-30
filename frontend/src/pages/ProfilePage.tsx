import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { extractApiError } from "../api/client";
import { updateMyProfile } from "../api/users";
import { useAuth } from "../context/AuthContext";
import {
  AI_PERSONA_OPTIONS,
  LANGUAGE_OPTIONS,
  type AIPersona,
  type ProgrammingLanguage,
  type UserRole,
} from "../types/auth";

const ROLE_BADGE_STYLES: Record<UserRole, string> = {
  student: "border-indigo-500/30 bg-indigo-500/15 text-indigo-300",
  mentor: "border-amber-500/30 bg-amber-500/15 text-amber-300",
  admin: "border-rose-500/30 bg-rose-500/15 text-rose-300",
};

export function ProfilePage() {
  const { user, setUser, logout } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [preferredLanguage, setPreferredLanguage] = useState<ProgrammingLanguage>(
    user?.preferred_language ?? "python"
  );
  const [aiPersona, setAiPersona] = useState<AIPersona>(
    user?.ai_persona_default ?? "socratic_guide"
  );
  const [bio, setBio] = useState(user?.bio ?? "");
  const [avatarUrl, setAvatarUrl] = useState(user?.avatar_url ?? "");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!user) return;
    setFullName(user.full_name);
    setPreferredLanguage(user.preferred_language);
    setAiPersona(user.ai_persona_default);
    setBio(user.bio ?? "");
    setAvatarUrl(user.avatar_url ?? "");
  }, [user]);

  if (!user) return null;

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setStatusMessage(null);
    setSaving(true);
    try {
      const updated = await updateMyProfile({
        full_name: fullName.trim(),
        preferred_language: preferredLanguage,
        ai_persona_default: aiPersona,
        bio: bio.trim() || null,
        avatar_url: avatarUrl.trim() || null,
      });
      setUser(updated);
      setStatusMessage("Profile updated successfully.");
    } catch (err) {
      setError(extractApiError(err, "Unable to save profile changes."));
    } finally {
      setSaving(false);
    }
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  const initials = user.full_name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");

  return (
    <main className="min-h-screen bg-slate-950 px-4 py-10 text-slate-100">
      <div className="mx-auto max-w-2xl">
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold tracking-[0.2em] text-indigo-400 uppercase">
              LogicLens Account
            </p>
            <h1 className="mt-1 text-2xl font-bold tracking-tight">Your Profile</h1>
          </div>
          <div className="flex items-center gap-3">
            <Link
              to="/dashboard"
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-sm font-medium text-slate-200 transition hover:bg-slate-800"
            >
              Dashboard
            </Link>
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-sm font-medium text-slate-300 transition hover:border-rose-500/40 hover:text-rose-300"
            >
              Sign out
            </button>
          </div>
        </header>

        <section className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6 shadow-xl sm:p-8">
          <div className="mb-6 flex flex-wrap items-center gap-4 border-b border-slate-800 pb-6">
            {user.avatar_url ? (
              <img
                src={user.avatar_url}
                alt={user.full_name}
                className="h-16 w-16 rounded-full border border-slate-700 object-cover"
              />
            ) : (
              <div className="flex h-16 w-16 items-center justify-center rounded-full border border-indigo-500/40 bg-indigo-500/15 text-lg font-semibold text-indigo-300">
                {initials || "LL"}
              </div>
            )}
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2.5">
                <h2 className="truncate text-lg font-semibold text-white">{user.full_name}</h2>
                <span
                  className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${ROLE_BADGE_STYLES[user.role]}`}
                >
                  {user.role}
                </span>
              </div>
              <p className="mt-0.5 text-sm text-slate-400">
                @{user.username} · {user.email}
              </p>
            </div>
          </div>

          <form onSubmit={handleSave} className="space-y-5">
            {error && (
              <div
                role="alert"
                className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3.5 py-2.5 text-sm text-rose-300"
              >
                {error}
              </div>
            )}
            {statusMessage && (
              <div
                role="status"
                className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-2.5 text-sm text-emerald-300"
              >
                {statusMessage}
              </div>
            )}

            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label htmlFor="fullName" className="mb-1.5 block text-sm font-medium text-slate-300">
                  Full name
                </label>
                <input
                  id="fullName"
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/30"
                />
              </div>

              <div>
                <label htmlFor="language" className="mb-1.5 block text-sm font-medium text-slate-300">
                  Preferred language
                </label>
                <select
                  id="language"
                  value={preferredLanguage}
                  onChange={(e) => setPreferredLanguage(e.target.value as ProgrammingLanguage)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/30"
                >
                  {LANGUAGE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="aiPersona" className="mb-1.5 block text-sm font-medium text-slate-300">
                Default AI coaching persona
              </label>
              <select
                id="aiPersona"
                value={aiPersona}
                onChange={(e) => setAiPersona(e.target.value as AIPersona)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/30"
              >
                {AI_PERSONA_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label} — {option.description}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="avatarUrl" className="mb-1.5 block text-sm font-medium text-slate-300">
                Avatar URL
              </label>
              <input
                id="avatarUrl"
                type="url"
                value={avatarUrl}
                onChange={(e) => setAvatarUrl(e.target.value)}
                placeholder="https://example.com/avatar.png"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/30"
              />
            </div>

            <div>
              <label htmlFor="bio" className="mb-1.5 block text-sm font-medium text-slate-300">
                Bio
              </label>
              <textarea
                id="bio"
                rows={4}
                maxLength={1000}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Share your learning goals or favorite algorithmic patterns..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/30"
              />
            </div>

            <div className="flex justify-end pt-2">
              <button
                type="submit"
                disabled={saving}
                className="rounded-lg bg-indigo-500 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {saving ? "Saving..." : "Save changes"}
              </button>
            </div>
          </form>
        </section>
      </div>
    </main>
  );
}
