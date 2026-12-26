// Saved product in the company's catalog (GET /api/items)
export type CatalogItem = {
  id: number;
  name: string;
  price: number;
};

export type ItemListResponse = {
  items: CatalogItem[];
  total: number;
  totalPages: number;
  currentPage: number;
};
