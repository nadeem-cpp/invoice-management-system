// Money math in integer paisa, so totals shown in the browser match the server
// exactly (the server rounds each amount half-up to 2 decimals, then sums).

/** Rupees -> paisa, rounded half-up like the server (1.005 -> 101, 2.675 -> 268). */
export function toPaisa(rupees: number | string | null | undefined): number {
  const n = Number(rupees);
  if (!Number.isFinite(n) || n === 0) return 0;
  // Shift the decimal point in the string form to avoid float error (1.005 * 100 = 100.49999...).
  const shifted = Number(`${Math.abs(n)}e2`);
  const paisa = Number.isFinite(shifted) ? Math.round(shifted) : Math.round(Math.abs(n) * 100);
  return n < 0 ? -paisa : paisa;
}

export function fromPaisa(paisa: number): number {
  return paisa / 100;
}

/** Value for a money <input>: never negative, NaN becomes 0. */
export function parseAmountInput(value: string): number {
  const n = Number(value);
  return Number.isFinite(n) && n > 0 ? n : 0;
}

/** Value for a quantity <input>: whole number, never negative. */
export function parseQuantityInput(value: string): number {
  const n = Math.trunc(Number(value));
  return Number.isFinite(n) && n > 0 ? n : 0;
}

export type LineInput = { quantity: number; price: number };

/** Same calculation the server does when the invoice is saved. */
export function invoiceTotals(lines: LineInput[], previousAmount: number, paidAmount: number) {
  const lineTotals = lines.map((l) => l.quantity * toPaisa(l.price));
  const current = lineTotals.reduce((sum, t) => sum + t, 0);
  const grand = current + toPaisa(previousAmount);
  const paid = toPaisa(paidAmount);
  return { lineTotals, current, grand, paid, remaining: grand - paid };
}
