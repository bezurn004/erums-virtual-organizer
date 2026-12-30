import type { ReactNode } from "react";
import { buildHash } from "../lib/router";

/** An item's name, linking to its page. Plain text when the game gave no item type. */
export function ItemLink({ id, children }: { id: number | null | undefined; children: ReactNode }) {
  if (id === null || id === undefined) return <>{children}</>;
  return <a href={buildHash("item", { id: String(id) })}>{children}</a>;
}
