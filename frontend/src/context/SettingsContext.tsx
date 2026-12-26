import { createContext, useContext, useEffect, useState } from "react";
import type { Company } from "@/types/company";
import { apiFetch, getToken } from "@/lib/api";
import { firstCapitalLetter } from "@/lib/utils";

// Name + logo of the last company that logged in on this browser, so the
// login page and tab title can show it before anyone is signed in.
export type Brand = { name: string; logo: string | null };

const BRAND_KEY = "company_brand";
const MAX_CACHED_LOGO = 1_000_000; // characters of base64; bigger logos are not cached
const DEFAULT_TITLE = "Invoice";
const DEFAULT_FAVICON = "/favicon.ico";

function readBrand(): Brand | null {
  try {
    const raw = localStorage.getItem(BRAND_KEY);
    return raw ? (JSON.parse(raw) as Brand) : null;
  } catch {
    return null;
  }
}

function writeBrand(company: Company) {
  const logo = company.logo && company.logo.length <= MAX_CACHED_LOGO ? company.logo : null;
  try {
    localStorage.setItem(BRAND_KEY, JSON.stringify({ name: company.name, logo }));
  } catch {
    // storage full or unavailable: the brand just isn't remembered
  }
}

function applyToDocument(brand: Brand | null) {
  document.title = brand?.name ? firstCapitalLetter(brand.name) : DEFAULT_TITLE;
  let icon = document.querySelector<HTMLLinkElement>('link[rel="icon"]');
  if (!icon) {
    icon = document.createElement("link");
    icon.rel = "icon";
    document.head.appendChild(icon);
  }
  icon.href = brand?.logo || DEFAULT_FAVICON;
}

type SettingsContextType = {
  settings: Company | null;
  setSettings: (newSettings: Company) => void;
  brand: Brand | null; // settings when logged in, otherwise the remembered company
};

const SettingsContext = createContext<SettingsContextType>({
  settings: null,
  setSettings: () => {},
  brand: null,
});

export function SettingsProvider({ children }: { children: React.ReactNode }) {
  const [settings, setSettingsState] = useState<Company | null>(null);
  const [cached] = useState<Brand | null>(readBrand);

  const setSettings = (company: Company) => {
    setSettingsState(company);
    writeBrand(company);
  };

  useEffect(() => {
    if (!getToken()) return;
    apiFetch<Company>("/api/settings")
      .then(setSettings)
      .catch((error) => console.error("Error fetching settings:", error));
  }, []);

  const brand: Brand | null = settings ? { name: settings.name, logo: settings.logo } : cached;

  useEffect(() => applyToDocument(brand), [brand?.name, brand?.logo]);

  return <SettingsContext.Provider value={{ settings, setSettings, brand }}>{children}</SettingsContext.Provider>;
}

export function useSettings() {
  return useContext(SettingsContext);
}
