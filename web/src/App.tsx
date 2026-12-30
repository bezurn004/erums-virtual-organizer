import { useApi, type S } from "./api/client";
import { FilterBar } from "./components/FilterBar";
import { VersionWarning } from "./components/VersionWarning";
import { useLive, type LiveStatus } from "./lib/live";
import { buildHash, useHash } from "./lib/router";
import { Character } from "./views/Character";
import { DockPanel } from "./views/DockPanel";
import { Factions } from "./views/Factions";
import { Equipment, Ships } from "./views/Gear";
import { Goods } from "./views/Goods";
import { ItemPage } from "./views/ItemPage";
import { Ledger } from "./views/Ledger";
import { MarketBoard } from "./views/MarketBoard";
import { MissionPage, Missions } from "./views/Missions";
import { PriceHistory } from "./views/PriceHistory";
import { ProducerMap } from "./views/ProducerMap";
import { RoutePlanner } from "./views/RoutePlanner";
import { Stockpile } from "./views/Stockpile";

export const PAGES = [
  ["", "Dock", DockPanel],
  ["routes", "Routes", RoutePlanner],
  ["market", "Market", MarketBoard],
  ["history", "History", PriceHistory],
  ["producers", "Producers", ProducerMap],
  ["stock", "Stock", Stockpile],
  ["ledger", "Ledger", Ledger],
  ["goods", "Goods", Goods],
  ["ships", "Ships", Ships],
  ["equipment", "Equipment", Equipment],
  ["missions", "Missions", Missions],
  ["character", "Character", Character],
  ["factions", "Factions", Factions],
] as const;

const LIVE_TEXT: Record<LiveStatus, string> = {
  connecting: "connecting",
  live: "live",
  offline: "offline",
};

export function App() {
  const { page } = useHash();
  const live = useLive();
  const health = useApi<S["Health"]>("/health");
  const current = PAGES.find(([p]) => p === page) ?? PAGES[0];
  // One item's or mission's page has no tab: it is opened from a name.
  const detail = page === "item" ? ItemPage : page === "mission" ? MissionPage : null;
  const View = detail ?? current[2];

  return (
    <>
      <header>
        <a className="brand" href="#/" title="Erum's Virtual Organizer">
          EVO
        </a>
        <nav>
          {PAGES.map(([p, label]) => (
            <a key={p} href={buildHash(p)} aria-current={!detail && p === current[0] ? "page" : undefined}>
              {label}
            </a>
          ))}
        </nav>
        <span
          className={`live live-${live}`}
          title={
            live === "live"
              ? "Updates arrive as you play"
              : "Not receiving live updates; pages refresh when you reload"
          }
        >
          ● {LIVE_TEXT[live]}
        </span>
      </header>
      <FilterBar />
      <main>
        <VersionWarning health={health.data} />
        <View />
      </main>
      <footer className="muted small">
        {health.data ? `back end ${health.data.version}` : "back end not reachable"} ·{" "}
        <a href="/docs">API docs</a>
      </footer>
    </>
  );
}
