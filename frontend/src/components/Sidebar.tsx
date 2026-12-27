import { NavLink } from "react-router";
import { MdAddCircleOutline, MdClose, MdInventory2, MdLogout, MdReceiptLong, MdSettings } from "react-icons/md";
import type { IconType } from "react-icons";
import { useSettings } from "@/context/SettingsContext";
import { clearToken } from "@/lib/api";
import { firstCapitalLetter } from "@/lib/utils";
import CompanyAvatar from "./CompanyAvatar";
import LabelToggle from "./LabelToggle";
import ThemeToggle from "./ThemeToggle";

type NavItem = { to: string; label: string; ur: string; icon: IconType };

const NAV: NavItem[] = [
  { to: "/dashboard", label: "New invoice", ur: "نیا بل", icon: MdAddCircleOutline },
  { to: "/invoices", label: "Invoices", ur: "بل", icon: MdReceiptLong },
  { to: "/items", label: "Items", ur: "اشیاء", icon: MdInventory2 },
  { to: "/settings", label: "Settings", ur: "ترتیبات", icon: MdSettings },
];

function logout() {
  clearToken();
  window.location.href = "/auth/login";
}

export default function Sidebar({ onClose }: { onClose?: () => void }) {
  const { settings } = useSettings();

  return (
    <div className="flex h-full flex-col">
      {/* Company */}
      <div className="mx-3 mt-3 flex items-center gap-3 rounded-xl border border-line bg-surface p-3">
        <CompanyAvatar name={settings?.name} logo={settings?.logo} />
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-ink">
            {settings ? firstCapitalLetter(settings.name) : "Loading…"}
          </p>
          <p className="truncate text-xs text-ink-muted">{settings?.email}</p>
        </div>
        {onClose && (
          <button onClick={onClose} className="icon-btn -mr-1 shrink-0 lg:hidden" aria-label="Close menu">
            <MdClose />
          </button>
        )}
      </div>

      {/* Navigation */}
      <nav className="mt-6 flex-1 space-y-1 px-3">
        <p className="px-3 pb-2 text-xs font-semibold uppercase tracking-wider text-ink-muted">Menu</p>
        {NAV.map(({ to, label, ur, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? "bg-brand/10 text-brand-ink ring-1 ring-inset ring-brand/30"
                  : "text-ink-muted hover:bg-raised hover:text-ink"
              }`
            }
          >
            {({ isActive }) => (
              <>
                <Icon className={`text-xl ${isActive ? "text-brand-ink" : "text-ink-subtle group-hover:text-ink"}`} />
                <span className="lbl-en flex-1">{label}</span>
                <span lang="ur" className="ur-hint ml-auto leading-none">
                  {ur}
                </span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="space-y-1 border-t border-line p-3">
        <LabelToggle />
        <ThemeToggle className="w-full justify-start" />
        <button onClick={logout} className="btn-ghost w-full justify-start text-ink-muted hover:text-danger">
          <MdLogout className="text-xl" />
          Log out
        </button>
        <p className="px-3 pt-2 text-xs text-ink-subtle">© {new Date().getFullYear()} Nadeem</p>
      </div>
    </div>
  );
}
