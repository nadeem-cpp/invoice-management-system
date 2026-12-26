import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router";
import { MdMenu } from "react-icons/md";
import CompanyAvatar from "@/components/CompanyAvatar";
import Sidebar from "@/components/Sidebar";
import { useSettings } from "@/context/SettingsContext";
import { firstCapitalLetter } from "@/lib/utils";

// Layout for logged-in pages: fixed sidebar on desktop, slide-out drawer on mobile.
export default function AppLayout() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  const { settings } = useSettings();

  useEffect(() => setOpen(false), [pathname]);

  return (
    <div className="min-h-screen lg:pl-64">
      {/* Mobile top bar */}
      <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-line bg-surface/90 px-4 backdrop-blur lg:hidden">
        <button onClick={() => setOpen(true)} className="icon-btn" aria-label="Open menu">
          <MdMenu />
        </button>
        <CompanyAvatar name={settings?.name} logo={settings?.logo} size="h-8 w-8" />
        <span className="truncate font-semibold text-ink">{settings ? firstCapitalLetter(settings.name) : ""}</span>
      </header>

      {/* Mobile backdrop */}
      {open && <div className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm lg:hidden" onClick={() => setOpen(false)} />}

      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 border-r border-line bg-surface transition-transform duration-200 lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <Sidebar onClose={() => setOpen(false)} />
      </aside>

      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 lg:px-10 lg:py-10">
        <Outlet />
      </main>
    </div>
  );
}
