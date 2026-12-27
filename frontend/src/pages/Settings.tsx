import { useEffect, useState } from "react";
import FieldLabel from "@/components/FieldLabel";
import LogoUpload from "@/components/LogoUpload";
import PageHeader from "@/components/PageHeader";
import { useSettings } from "@/context/SettingsContext";
import { apiFetch } from "@/lib/api";
import type { Company } from "@/types/company";

export default function Settings() {
  const { settings, setSettings } = useSettings();
  const [form, setForm] = useState<Company | null>(settings);
  const [logo, setLogo] = useState(settings?.logo || "");
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (settings) {
      setForm(settings);
      setLogo(settings.logo || "");
    }
  }, [settings]);

  // Only enable Save when something changed.
  const isEdited = !!form && (JSON.stringify(form) !== JSON.stringify(settings) || logo !== (settings?.logo || ""));

  const update = (patch: Partial<Company>) => {
    setNotice("");
    setForm((prev) => (prev ? { ...prev, ...patch } : prev));
  };

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    setLoading(true);
    setNotice("");
    setError("");
    try {
      const saved = await apiFetch<Company>("/api/settings", {
        method: "PUT",
        body: JSON.stringify({ name: form.name, address: form.address, contacts: form.contacts, logo }),
      });
      setSettings(saved);
      setNotice("Settings saved.");
    } catch (err) {
      setError(`Error saving settings: ${err instanceof Error ? err.message : err}`);
    } finally {
      setLoading(false);
    }
  }

  if (!form) {
    return (
      <>
        <PageHeader title="Settings" />
        <p className="text-ink-subtle">Loading…</p>
      </>
    );
  }

  return (
    <form onSubmit={save} className="max-w-3xl">
      <PageHeader
        title="Settings"
        description="Your company details appear on every invoice."
        actions={
          <button type="submit" disabled={!isEdited || loading} className="btn-primary">
            {loading ? "Saving…" : "Save changes"}
          </button>
        }
      />

      {notice && <p className="alert-success mb-6">{notice}</p>}
      {error && <p className="alert-error mb-6">{error}</p>}

      <div className="space-y-6">
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Company logo</h2>
          </div>
          <div className="card-body">
            <LogoUpload
              logo={logo}
              setLogo={(value) => {
                setNotice("");
                setLogo(value);
              }}
            />
          </div>
        </section>

        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Company details</h2>
          </div>
          <div className="card-body grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <FieldLabel en="Company name" ur="نام" htmlFor="company-name" />
              <input id="company-name" type="text" dir="auto" className="input" value={form.name} onChange={(e) => update({ name: e.target.value })} />
            </div>
            <div className="sm:col-span-2">
              <FieldLabel en="Address" ur="پتہ" htmlFor="company-address" />
              <input id="company-address" type="text" dir="auto" className="input" value={form.address} onChange={(e) => update({ address: e.target.value })} />
            </div>
            <div className="sm:col-span-2">
              <FieldLabel en="Email (login)" ur="ای میل" htmlFor="company-email" />
              <input id="company-email" type="email" readOnly className="input" value={form.email} />
            </div>
          </div>
        </section>

        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Contact numbers</h2>
            <span className="text-sm text-ink-subtle">Printed under the company name</span>
          </div>
          <div className="card-body grid gap-4 sm:grid-cols-2">
            {form.contacts.map((contact, index) => (
              <div key={index}>
                <FieldLabel en={`Number ${index + 1}`} ur={`نمبر ${index + 1}`} htmlFor={`contact-${index}`} />
                <input
                  id={`contact-${index}`}
                  type="tel"
                  className="input"
                  placeholder="e.g. 0300-1234567"
                  value={contact || ""}
                  onChange={(e) => update({ contacts: form.contacts.map((c, i) => (i === index ? e.target.value : c)) })}
                />
              </div>
            ))}
          </div>
        </section>
      </div>
    </form>
  );
}
