import { useEffect, useState } from "react";
import { Navigate } from "react-router";
import { IoEyeOffOutline, IoEyeOutline } from "react-icons/io5";
import { MdStorefront } from "react-icons/md";
import { useSettings } from "@/context/SettingsContext";
import { ApiError, apiFetch, setToken } from "@/lib/api";
import type { Company } from "@/types/company";
import FieldLabel from "@/components/FieldLabel";

// One-time page on a fresh install: creates the company account. The server refuses it
// once any company exists, and this page then sends you to the login page.
export default function SetupPage() {
  const { setSettings } = useSettings();
  const [needsSetup, setNeedsSetup] = useState<boolean | null>(null);
  const [name, setName] = useState("");
  const [address, setAddress] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    apiFetch<{ needsSetup: boolean }>("/api/setup")
      .then((r) => setNeedsSetup(r.needsSetup))
      .catch(() => setNeedsSetup(false));
  }, []);

  if (needsSetup === false) return <Navigate to="/auth/login" replace />;
  if (needsSetup === null) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!name.trim()) return setError("Enter your company name.");
    if (password.length < 8) return setError("Password must be at least 8 characters.");
    if (password !== confirm) return setError("The two passwords don't match.");

    setSaving(true);
    try {
      const result = await apiFetch<{ access_token: string }>("/api/setup", {
        method: "POST",
        body: JSON.stringify({ name: name.trim(), address: address.trim(), phone: phone.trim(), email: email.trim(), password }),
      });
      setToken(result.access_token);
      setSettings(await apiFetch<Company>("/api/settings"));
      window.location.href = "/dashboard";
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        window.location.href = "/auth/login";
        return;
      }
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
      setSaving(false);
    }
  };

  return (
    <div className="w-full max-w-md">
      <div className="mb-8 text-center">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand/10 text-3xl text-brand-ink">
          <MdStorefront />
        </div>
        <h1 className="mt-4 text-2xl font-bold text-ink">Welcome</h1>
        <p className="mt-1 text-sm text-ink-muted">Set up your company to start making invoices.</p>
      </div>

      <form onSubmit={handleSubmit} className="card card-body space-y-4">
        {error && <p className="alert-error">{error}</p>}

        <div>
          <FieldLabel en="Company name" ur="نام" htmlFor="name" />
          <input id="name" className="input" value={name} onChange={(e) => setName(e.target.value)} maxLength={200} required autoFocus />
        </div>

        <div>
          <FieldLabel en="Address (optional)" ur="پتہ" htmlFor="address" />
          <input id="address" className="input" value={address} onChange={(e) => setAddress(e.target.value)} maxLength={500} />
        </div>

        <div>
          <FieldLabel en="Phone number (optional)" ur="فون نمبر" htmlFor="phone" />
          <input
            id="phone"
            type="tel"
            className="input"
            placeholder="e.g. 0300-1234567"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            maxLength={30}
          />
          <p className="mt-1.5 text-sm text-ink-subtle">Printed on your bills. You can add a second number later in Settings.</p>
        </div>

        <div>
          <FieldLabel en="Email (used to log in)" ur="ای میل" htmlFor="email" />
          <input
            id="email"
            type="email"
            autoComplete="email"
            placeholder="you@company.com"
            className="input"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>

        <div>
          <FieldLabel en="Password (at least 8 characters)" htmlFor="password" />
          <div className="relative">
            <input
              id="password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              className="input pr-10"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              required
            />
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              className="absolute inset-y-0 right-0 flex w-10 items-center justify-center text-ink-muted hover:text-ink"
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? <IoEyeOffOutline className="h-5 w-5" /> : <IoEyeOutline className="h-5 w-5" />}
            </button>
          </div>
        </div>

        <div>
          <FieldLabel en="Confirm password" htmlFor="confirm" />
          <input
            id="confirm"
            type={showPassword ? "text" : "password"}
            autoComplete="new-password"
            className="input"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            required
          />
        </div>

        <button type="submit" className="btn-primary w-full py-2.5" disabled={saving}>
          {saving ? "Creating…" : "Create company"}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-ink-subtle">Write down your email and password. You'll need them to log in.</p>
    </div>
  );
}
