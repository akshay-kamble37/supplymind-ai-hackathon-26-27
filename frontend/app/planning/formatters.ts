/**
 * Reusable currency, numerical, quantity, duration, and label formatting helpers
 * for the SupplyMind AI Planning Assistant dashboard.
 *
 * Rules:
 * - Always convert `*_paise` values via `formatInrFromPaise` (divide by 100 once).
 * - Always format pre-converted rupee values via `formatInrRupees` (never divide by 100).
 * - Handle null, undefined, NaN, and missing values safely without crashing.
 */

export type UnknownRecord = Record<string, unknown>;

export function isRecord(value: unknown): value is UnknownRecord {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

export function safeNumber(value: unknown): number | null {
  if (value === null || value === undefined || value === "") return null;
  if (typeof value === "boolean") return null;
  const num = Number(value);
  return Number.isFinite(num) ? num : null;
}

export function safeText(value: unknown, fallback = "—"): string {
  if (value === null || value === undefined || value === "") return fallback;
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  try {
    return JSON.stringify(value);
  } catch {
    return fallback;
  }
}

export function formatLabel(value: unknown): string {
  const raw = safeText(value, "");
  if (!raw) return "—";
  return raw
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

function resolveNumberLocale(locale?: string): string {
  if (locale && locale.trim()) return locale === "en" ? "en-IN" : locale;
  if (typeof document !== "undefined" && document.documentElement.lang) {
    return document.documentElement.lang === "en" ? "en-IN" : document.documentElement.lang;
  }
  return "en-IN";
}

function formatInrAmount(amountInRupees: number, locale?: string): string {
  const isWhole = Number.isInteger(amountInRupees);
  return new Intl.NumberFormat(resolveNumberLocale(locale), {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: isWhole ? 0 : 2,
    maximumFractionDigits: 2,
  }).format(amountInRupees);
}

/** Convert an integer/numeric paise amount to formatted INR (e.g. 1800000 -> ₹18,000). */
export function formatInrFromPaise(paise: unknown, locale?: string): string {
  const numeric = safeNumber(paise);
  if (numeric === null) return "—";
  return formatInrAmount(numeric / 100, locale);
}

/** Format a value that is ALREADY denominated in rupees (never divides by 100). */
export function formatInrRupees(rupees: unknown, locale?: string): string {
  const numeric = safeNumber(rupees);
  if (numeric === null) return "—";
  return formatInrAmount(numeric, locale);
}

export function formatNumber(value: unknown, locale?: string): string {
  const numeric = safeNumber(value);
  if (numeric === null) return "—";
  return new Intl.NumberFormat(resolveNumberLocale(locale), {
    maximumFractionDigits: 2,
  }).format(numeric);
}

export function formatQuantity(value: unknown, unit = "units", locale?: string): string {
  const numeric = safeNumber(value);
  if (numeric === null) return "—";
  const formatted = formatNumber(numeric, locale);
  if (!unit) return formatted;
  const resolvedUnit = numeric === 1 && unit === "units" ? "unit" : unit;
  return `${formatted} ${resolvedUnit}`;
}

export function formatPercent(value: unknown, isFraction = true): string {
  const numeric = safeNumber(value);
  if (numeric === null) return "—";
  const pct = isFraction ? numeric * 100 : numeric;
  const formatted = Number.isInteger(pct) ? String(pct) : pct.toFixed(1).replace(/\.0$/, "");
  return `${formatted}%`;
}

export function formatDays(value: unknown): string {
  const numeric = safeNumber(value);
  if (numeric === null) return "—";
  if (numeric === 1) return "1 day";
  return `${formatNumber(numeric)} days`;
}

export function formatDurationMs(ms: unknown): string {
  const numeric = safeNumber(ms);
  if (numeric === null || numeric < 0) return "—";
  if (numeric >= 1000) return `${(numeric / 1000).toFixed(2)} s`;
  if (numeric >= 10) return `${Math.round(numeric)} ms`;
  return `${numeric.toFixed(1).replace(/\.0$/, "")} ms`;
}

export function formatTimestamp(unixSeconds: unknown): string {
  const numeric = safeNumber(unixSeconds);
  if (numeric === null || numeric <= 0) return "—";
  try {
    return new Intl.DateTimeFormat("en-IN", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(numeric * 1000));
  } catch {
    return "—";
  }
}

export function shortTraceId(traceId: unknown): string {
  const raw = safeText(traceId, "");
  if (!raw) return "—";
  return raw.length > 10 ? `${raw.slice(0, 8)}…` : raw;
}
