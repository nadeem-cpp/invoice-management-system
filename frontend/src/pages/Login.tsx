import { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { IoEyeOffOutline, IoEyeOutline } from "react-icons/io5";
import { useAuth } from "@/context/AuthContext";
import { useSettings } from "@/context/SettingsContext";
import { apiFetch, setToken } from "@/lib/api";
import type { Company } from "@/types/company";
import CompanyAvatar from "@/components/CompanyAvatar";
import { firstCapitalLetter } from "@/lib/utils";
import { MdReceiptLong } from "react-icons/md";

export default function LoginPage() {
  const { loggedIn, ready } = useAuth();
  const { setSettings, brand } = useSettings();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  // Fresh install with no company yet: go to the one-time setup page.
  useEffect(() => {
    apiFetch<{ needsSetup: boolean }>("/api/setup")
      .then((r) => r.needsSetup && navigate("/setup", { replace: true }))
      .catch(() => {});
  }, [navigate]);

  if (ready && loggedIn) return <Navigate to="/dashboard" replace />;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const result = await apiFetch<{ access_token: string }>("/api/auth/signin", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(result.access_token);
    } catch {
      setError("Invalid email or password");
      setLoading(false);
      return;
    }

    try {
      setSettings(await apiFetch<Company>("/api/settings"));
      window.location.href = "/dashboard";
    } catch (err) {
      console.error("Error fetching settings:", err);
      setError("Error fetching settings. Please try again.");
      setLoading(false);
    }
  };

  return (
    <div className="w-full max-w-sm">
      <div className="mb-8 text-center">
        {brand ? (
          <>
            <CompanyAvatar name={brand.name} logo={brand.logo} size="mx-auto h-16 w-16" />
            <h1 className="mt-4 text-2xl font-bold text-ink">{firstCapitalLetter(brand.name)}</h1>
            <p className="mt-1 text-sm text-ink-muted">Log in to manage your invoices</p>
          </>
        ) : (
          <>
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand/10 text-3xl text-brand-ink">
              <MdReceiptLong />
            </div>
            <h1 className="mt-4 text-2xl font-bold text-ink">Log in</h1>
            <p className="mt-1 text-sm text-ink-muted">Manage your invoices</p>
          </>
        )}
      </div>

      <form onSubmit={handleSubmit} className="card card-body space-y-4">
        {error && <p className="alert-error">{error}</p>}

        <div>
          <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-ink-muted">
            Email
          </label>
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
          <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-ink-muted">
            Password
          </label>
          <div className="relative">
            <input
              id="password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              className="input pr-10"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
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

        <button type="submit" className="btn-primary w-full py-2.5" disabled={loading}>
          {loading ? "Logging in…" : "Log in"}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-ink-subtle">Need an account? Ask your administrator to create one.</p>
    </div>
  );
}
