// Formatting shared by every view. Prices always show their age (spec:
// "stale data must never look current").

const nf = new Intl.NumberFormat("en-US");

export function credits(n: number | null | undefined): string {
  return n === null || n === undefined ? "—" : nf.format(n);
}

export function signed(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  return (n > 0 ? "+" : "") + nf.format(n);
}

export function hoursSince(iso: string | null | undefined, now = Date.now()): number | null {
  if (!iso) return null;
  const t = Date.parse(iso);
  if (Number.isNaN(t)) return null;
  return Math.max(0, (now - t) / 3_600_000);
}

/** "now", "12 min", "5 h", "3 d". */
export function ageText(hours: number | null | undefined): string {
  if (hours === null || hours === undefined) return "never";
  if (hours < 1 / 60) return "now";
  if (hours < 1) return `${Math.round(hours * 60)} min`;
  if (hours < 48) return `${Math.round(hours)} h`;
  return `${Math.round(hours / 24)} d`;
}

/** 0 fresh (under 1 h), 1 recent (under 6 h), 2 today (under 24 h),
 * 3 old (under 3 days), 4 stale. Drives the shading. */
export function ageLevel(hours: number | null | undefined): 0 | 1 | 2 | 3 | 4 {
  if (hours === null || hours === undefined) return 4;
  if (hours < 1) return 0;
  if (hours < 6) return 1;
  if (hours < 24) return 2;
  if (hours < 72) return 3;
  return 4;
}

export function dateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export const SOURCE_LABEL: Record<string, string> = {
  dock: "docked",
  price_update: "docked (update)",
  best_price: "best-price report",
};

/** Every word typed appears somewhere in the name, in any order:
 * "ore prem" finds "Premium Ferric Ore". */
export function nameMatches(name: string | null | undefined, search: string): boolean {
  const n = (name ?? "").toLowerCase();
  return search
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean)
    .every((w) => n.includes(w));
}

/** The game's kinds of merchandise, and EVO's two kinds of goods. */
export const KIND_LABEL: Record<string, string> = {
  ship: "Ship",
  lightweapon: "Small port",
  heavyweapon: "Large port",
  turretweapon: "Turret",
  battery: "Battery",
  trade_goods: "Trade good",
  ores: "Ore",
};
