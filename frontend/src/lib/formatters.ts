const labels: Record<string, string> = {
  pending: "Pending", payment_pending: "Payment pending", preparing: "Preparing", ready: "Ready",
  completed: "Completed", cancelled: "Cancelled", failed: "Failed", refunded: "Refunded",
  active: "Active", inactive: "Inactive", online: "Online", offline: "Offline", unavailable: "Unavailable",
  dine_in: "Dine-in", takeaway: "Takeaway", pickup: "Pickup", delivery: "Delivery",
};

const CURRENCY_ALIASES: Record<string, string> = {
  "₹": "INR",
  rs: "INR",
  "rs.": "INR",
  inr: "INR",
  $: "USD",
  us$: "USD",
  usd: "USD",
  "€": "EUR",
  eur: "EUR",
  "£": "GBP",
  gbp: "GBP",
};

function normalizeCurrency(currency?: string | null) {
  const cleaned = (currency || "").trim();
  if (!cleaned) return "INR";
  const alias = CURRENCY_ALIASES[cleaned.toLowerCase()];
  if (alias) return alias;
  return /^[a-z]{3}$/i.test(cleaned) ? cleaned.toUpperCase() : "INR";
}

export function formatCurrency(value: number | null | undefined, currency = "INR", locale?: string) {
  const numeric = Number(value ?? 0);
  const safeValue = Number.isFinite(numeric) ? numeric : 0;
  const resolvedLocale = locale || "en-IN";
  const normalized = normalizeCurrency(currency);
  try {
    return new Intl.NumberFormat(resolvedLocale, { style: "currency", currency: normalized, maximumFractionDigits: 2 }).format(safeValue);
  } catch {
    return new Intl.NumberFormat(resolvedLocale, { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(safeValue);
  }
}

export function formatDateTime(value?: string | Date | null, timezone?: string, locale?: string) {
  if (!value) return "—";
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  const resolvedLocale = locale || "en-IN";
  const cleanTimezone = timezone?.trim() || undefined;
  try {
    return new Intl.DateTimeFormat(resolvedLocale, { dateStyle: "medium", timeStyle: "short", timeZone: cleanTimezone }).format(date);
  } catch {
    return new Intl.DateTimeFormat(resolvedLocale, { dateStyle: "medium", timeStyle: "short" }).format(date);
  }
}
export function formatDuration(seconds: number | null | undefined) { const total = Math.max(0, Math.round(Number(seconds || 0))); const minutes = Math.floor(total / 60); return minutes ? `${minutes}m ${total % 60}s` : `${total}s`; }
export function labelFor(value?: string | null) { if (!value) return "—"; return labels[value.toLowerCase()] || value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase()); }
export const formatCategoryName = (value?: string | null) => value?.trim() || "Uncategorised";
export const formatOrderStatus = labelFor;
export const formatPaymentStatus = labelFor;
