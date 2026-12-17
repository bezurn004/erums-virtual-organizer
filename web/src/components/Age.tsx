import { ageLevel, ageText, hoursSince, SOURCE_LABEL } from "../lib/format";

/** How old a price is, shaded by age. Best-price reports (seen from another
 * station, not docked) are marked apart from docked prices. */
export function Age({
  at,
  hours,
  source,
}: {
  at?: string | null;
  hours?: number | null;
  source?: string | null;
}) {
  const h = hours ?? hoursSince(at);
  const level = ageLevel(h);
  const report = source === "best_price";
  const title = [
    at ? new Date(at).toLocaleString() : null,
    source ? SOURCE_LABEL[source] ?? source : null,
  ]
    .filter(Boolean)
    .join(" · ");
  return (
    <span className={`age age-${level}${report ? " report" : ""}`} title={title || undefined}>
      {report ? "≈ " : ""}
      {ageText(h)}
    </span>
  );
}

/** A price with its age next to it. */
export function Price({
  value,
  at,
  hours,
  source,
}: {
  value: number | null | undefined;
  at?: string | null;
  hours?: number | null;
  source?: string | null;
}) {
  if (value === null || value === undefined) return <span className="muted">—</span>;
  return (
    <span className="price">
      <span className="num">{value.toLocaleString("en-US")}</span>{" "}
      <Age at={at} hours={hours} source={source} />
    </span>
  );
}
