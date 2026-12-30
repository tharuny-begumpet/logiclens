import { useMemo, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AtSign,
  Check,
  Code2,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  Mail,
  User as UserIcon,
} from "lucide-react";
import { extractApiError } from "../api/client";
import { AuthLayout } from "../components/AuthLayout";
import { useAuth } from "../context/AuthContext";
import { LANGUAGE_OPTIONS, type ProgrammingLanguage } from "../types/auth";

interface PasswordCheck {
  id: string;
  label: string;
  met: boolean;
}

const STRENGTH_META: ReadonlyArray<{
  label: string;
  color: string;
  textColor: string;
  width: string;
}> = [
  { label: "Very Weak", color: "bg-rose-500", textColor: "text-rose-400", width: "20%" },
  { label: "Weak", color: "bg-orange-500", textColor: "text-orange-400", width: "40%" },
  { label: "Medium", color: "bg-amber-400", textColor: "text-amber-300", width: "60%" },
  { label: "Strong", color: "bg-lime-400", textColor: "text-lime-300", width: "80%" },
  { label: "Very Strong", color: "bg-emerald-400", textColor: "text-emerald-300", width: "100%" },
];

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [preferredLanguage, setPreferredLanguage] = useState<ProgrammingLanguage>("python");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const checks = useMemo<PasswordCheck[]>(
    () => [
      { id: "len", label: "Minimum 8 characters", met: password.length >= 8 },
      { id: "upper", label: "Uppercase letter (A–Z)", met: /[A-Z]/.test(password) },
      { id: "lower", label: "Lowercase letter (a–z)", met: /[a-z]/.test(password) },
      { id: "num", label: "Number (0–9)", met: /\d/.test(password) },
      { id: "spec", label: "Special character (!@#$…)", met: /[^A-Za-z0-9]/.test(password) },
    ],
    [password]
  );

  const metCount = checks.filter((c) => c.met).length;
  const strengthIndex = Math.max(0, Math.min(4, metCount - 1));
  const strength = STRENGTH_META[strengthIndex];
  const passwordsMismatch = confirmPassword.length > 0 && confirmPassword !== password;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      await register({
        full_name: fullName.trim(),
        username: username.trim(),
        email: email.trim(),
        password,
        preferred_language: preferredLanguage,
      });
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(extractApiError(err, "Unable to create account. Please review your details."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Start building pattern recognition and algorithmic clarity."
      footer={
        <p className="text-slate-400">
          Already have an account?{" "}
          <Link
            to="/login"
            className="font-semibold text-indigo-400 transition hover:text-indigo-300"
          >
            Sign in
          </Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div
            role="alert"
            className="ll-shake rounded-xl border border-rose-500/35 bg-rose-500/10 px-4 py-3 text-sm text-rose-200"
          >
            {error}
          </div>
        )}

        <div className="grid gap-3.5 sm:grid-cols-2">
          <div>
            <label
              htmlFor="fullName"
              className="mb-1.5 block text-xs font-semibold tracking-wide text-slate-300 uppercase"
            >
              Full name
            </label>
            <div className="group relative">
              <UserIcon className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-500 transition group-focus-within:text-indigo-400" />
              <input
                id="fullName"
                type="text"
                required
                autoComplete="name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Ada Lovelace"
                className="w-full rounded-xl border border-white/10 bg-slate-950/70 py-2.5 pr-3 pl-10 text-sm text-slate-100 placeholder-slate-500 outline-none transition-all duration-200 focus:border-indigo-400/70 focus:bg-slate-950 focus:ring-4 focus:ring-indigo-500/15"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="username"
              className="mb-1.5 block text-xs font-semibold tracking-wide text-slate-300 uppercase"
            >
              Username
            </label>
            <div className="group relative">
              <AtSign className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-500 transition group-focus-within:text-indigo-400" />
              <input
                id="username"
                type="text"
                required
                minLength={3}
                maxLength={64}
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="ada_lovelace"
                className="w-full rounded-xl border border-white/10 bg-slate-950/70 py-2.5 pr-3 pl-10 text-sm text-slate-100 placeholder-slate-500 outline-none transition-all duration-200 focus:border-indigo-400/70 focus:bg-slate-950 focus:ring-4 focus:ring-indigo-500/15"
              />
            </div>
          </div>
        </div>

        <div>
          <label
            htmlFor="email"
            className="mb-1.5 block text-xs font-semibold tracking-wide text-slate-300 uppercase"
          >
            Email
          </label>
          <div className="group relative">
            <Mail className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-500 transition group-focus-within:text-indigo-400" />
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full rounded-xl border border-white/10 bg-slate-950/70 py-2.5 pr-3.5 pl-10 text-sm text-slate-100 placeholder-slate-500 outline-none transition-all duration-200 focus:border-indigo-400/70 focus:bg-slate-950 focus:ring-4 focus:ring-indigo-500/15"
            />
          </div>
        </div>

        <div>
          <label
            htmlFor="password"
            className="mb-1.5 block text-xs font-semibold tracking-wide text-slate-300 uppercase"
          >
            Password
          </label>
          <div className="group relative">
            <Lock className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-500 transition group-focus-within:text-indigo-400" />
            <input
              id="password"
              type={showPassword ? "text" : "password"}
              required
              minLength={8}
              maxLength={72}
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Create a strong password"
              className="w-full rounded-xl border border-white/10 bg-slate-950/70 py-2.5 pr-11 pl-10 text-sm text-slate-100 placeholder-slate-500 outline-none transition-all duration-200 focus:border-indigo-400/70 focus:bg-slate-950 focus:ring-4 focus:ring-indigo-500/15"
            />
            <button
              type="button"
              onClick={() => setShowPassword((prev) => !prev)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute top-1/2 right-2.5 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-lg text-slate-400 transition-all hover:bg-white/5 hover:text-slate-100 active:scale-90"
            >
              <span
                key={showPassword ? "p-vis" : "p-hid"}
                className="ll-pop inline-flex items-center justify-center"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </span>
            </button>
          </div>

          {/* Live password strength meter */}
          {password.length > 0 && (
            <div className="ll-fade-in mt-3 space-y-2.5 rounded-xl border border-white/8 bg-slate-950/55 p-3">
              <div className="flex items-center justify-between text-[11px]">
                <span className="font-medium text-slate-400">Password strength</span>
                <span className={`font-semibold transition-colors ${strength.textColor}`}>
                  {strength.label}
                </span>
              </div>
              <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className={`h-full rounded-full transition-all duration-300 ease-out ${strength.color}`}
                  style={{ width: strength.width }}
                />
              </div>
              <ul className="grid grid-cols-1 gap-1.5 pt-0.5 sm:grid-cols-2">
                {checks.map((check) => (
                  <li
                    key={check.id}
                    className={`flex items-center gap-2 text-[11px] transition-colors duration-200 ${
                      check.met ? "text-emerald-300" : "text-slate-500"
                    }`}
                  >
                    <span
                      className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full border transition-all duration-200 ${
                        check.met
                          ? "ll-pop border-emerald-400/60 bg-emerald-500/20 text-emerald-300"
                          : "border-slate-700 bg-slate-900 text-transparent"
                      }`}
                    >
                      <Check className="h-2.5 w-2.5 stroke-[3]" />
                    </span>
                    <span>{check.label}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <div>
          <label
            htmlFor="confirmPassword"
            className="mb-1.5 block text-xs font-semibold tracking-wide text-slate-300 uppercase"
          >
            Confirm password
          </label>
          <div className="group relative">
            <Lock className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-500 transition group-focus-within:text-indigo-400" />
            <input
              id="confirmPassword"
              type={showConfirmPassword ? "text" : "password"}
              required
              minLength={8}
              maxLength={72}
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Re-enter your password"
              className={`w-full rounded-xl border bg-slate-950/70 py-2.5 pr-11 pl-10 text-sm text-slate-100 placeholder-slate-500 outline-none transition-all duration-200 focus:bg-slate-950 focus:ring-4 ${
                passwordsMismatch
                  ? "border-rose-500/60 focus:border-rose-400 focus:ring-rose-500/15"
                  : "border-white/10 focus:border-indigo-400/70 focus:ring-indigo-500/15"
              }`}
            />
            <button
              type="button"
              onClick={() => setShowConfirmPassword((prev) => !prev)}
              aria-label={showConfirmPassword ? "Hide confirm password" : "Show confirm password"}
              className="absolute top-1/2 right-2.5 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-lg text-slate-400 transition-all hover:bg-white/5 hover:text-slate-100 active:scale-90"
            >
              <span
                key={showConfirmPassword ? "c-vis" : "c-hid"}
                className="ll-pop inline-flex items-center justify-center"
              >
                {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </span>
            </button>
          </div>
          {passwordsMismatch && (
            <p className="ll-fade-in mt-1 text-[11px] font-medium text-rose-400">
              Passwords do not match.
            </p>
          )}
        </div>

        <div>
          <label
            htmlFor="language"
            className="mb-1.5 block text-xs font-semibold tracking-wide text-slate-300 uppercase"
          >
            Preferred programming language
          </label>
          <div className="group relative">
            <Code2 className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-500 transition group-focus-within:text-indigo-400" />
            <select
              id="language"
              value={preferredLanguage}
              onChange={(e) => setPreferredLanguage(e.target.value as ProgrammingLanguage)}
              className="w-full rounded-xl border border-white/10 bg-slate-950/70 py-2.5 pr-3.5 pl-10 text-sm text-slate-100 outline-none transition-all duration-200 focus:border-indigo-400/70 focus:bg-slate-950 focus:ring-4 focus:ring-indigo-500/15"
            >
              {LANGUAGE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value} className="bg-slate-900">
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting || passwordsMismatch}
          className="ll-btn-press mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 to-violet-500 px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-indigo-500/25 hover:from-indigo-400 hover:to-violet-400 hover:shadow-indigo-500/40 disabled:cursor-not-allowed disabled:opacity-65"
        >
          {submitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Creating account...
            </>
          ) : (
            "Create account"
          )}
        </button>
      </form>
    </AuthLayout>
  );
}
