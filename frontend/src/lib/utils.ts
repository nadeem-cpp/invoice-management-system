export function firstCapitalLetter(text: string = "") {
  return text
    .split(" ")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

// Always 2 decimals: the browser's currency data gives PKR zero fraction digits,
// which would show 103.68 as "PKR 104".
const PKR = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "PKR",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatPKR(value: number | string | null | undefined) {
  const n = Number(value || 0);
  return PKR.format(Number.isFinite(n) ? n : 0);
}

export function formatDate(value: string | Date) {
  return new Date(value).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

/** Today's date as YYYY-MM-DD in the user's own time zone (not UTC). */
export function today() {
  return toDateInput(new Date());
}

export function toDateInput(d: Date) {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

/** Date part of a server date ("2025-06-01T00:00:00") without time-zone shifting. */
export function serverDateToInput(value: string) {
  return /^\d{4}-\d{2}-\d{2}/.test(value) ? value.slice(0, 10) : toDateInput(new Date(value));
}

export function initials(name: string = "") {
  return (
    name
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((w) => w[0]!.toUpperCase())
      .join("") || "?"
  );
}
