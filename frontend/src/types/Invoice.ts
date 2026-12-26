export type Product = {
  item: string;
  quantity: number;
  price: number;
  total: number;
};

// Row returned by GET /api/invoices
export type InvoiceSummary = {
  id: number;
  name: string;
  date: string;
  grandTotal: number;
  currentTotal: number;
  paidAmount: number;
  remainingAmount: number;
  paidAmountDate: string;
};

// Body for POST /api/invoices
export type InvoicePayload = {
  name: string;
  date: string;
  products: Product[];
  currentTotal: number;
  previousAmount: number;
  grandTotal: number;
  paidAmount: number;
  paidAmountDate: string;
  remainingAmount: number;
};
