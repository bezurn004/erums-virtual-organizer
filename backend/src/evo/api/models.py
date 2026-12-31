"""Response shapes of the API.

They document the JSON in /docs and in the OpenAPI schema, from which the
web UI's TypeScript types are generated (web/src/api/schema.d.ts, checked
in CI). Prices follow the project naming: buy_price is what a station
charges you, sell_price is what it pays you.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from evo.filters import Filters


class StationRef(BaseModel):
    station_id: int | None
    name: str | None
    location: str | None = Field(description='Sector label as in game, e.g. "Deneb K-5"')
    dynamic_economy: bool = Field(
        default=False, description="Stock and prices change with what players sell there"
    )


class Health(BaseModel):
    status: str
    version: str
    database: str
    schema_revision: str | None = None
    raw_events: int | None = None
    plugin_version: str | None = Field(
        default=None, description="Version of the plugin that connected last"
    )


class StationSummary(BaseModel):
    station_id: int
    name: str | None
    location: str
    sector_id: int
    system_id: int
    system_name: str | None
    space: str | None
    station_type: str | None
    faction: str | None
    confirmed_at: str | None
    last_docked_at: str | None
    items_priced: int
    dynamic_economy: bool = False


class PriceRow(BaseModel):
    item_type_id: int
    item_name: str | None
    station: StationRef
    buy_price: int | None
    buy_observed_at: str | None
    sell_price: int | None
    sell_observed_at: str | None
    sell_source: str | None = Field(description="dock, price_update or best_price")


class StationDetail(StationRef):
    sector_id: int
    system_id: int
    space: str | None
    station_type: str | None
    faction: str | None
    confirmed_at: str | None
    last_docked_at: str | None
    market: list[PriceRow]


class Item(BaseModel):
    item_type_id: int
    item_name: str
    volume_cu: float | None
    priced_at: int = Field(description="Stations with a fresh price for it")


class HistoryPoint(BaseModel):
    observed_at: str
    station: StationRef
    buy_price: int | None
    sell_price: int | None
    source: str = Field(description="dock, price_update or best_price")


class RouteStation(BaseModel):
    station_id: int
    name: str | None
    location: str
    space: str | None
    dynamic_economy: bool = False
    price_age_hours: float
    price_source: str


class Route(BaseModel):
    item_type_id: int
    item_name: str
    volume_cu: float | None
    buy_at: RouteStation
    sell_at: RouteStation
    buy_price: int
    sell_price: int
    profit_per_unit: int
    profit_per_cu: float
    units: int
    profit_per_hold: int
    capital: int
    jumps: int | None
    systems: int | None = Field(None, description="System hops between the two stations")
    profit_per_jump: float | None


class RouteParamsOut(BaseModel):
    cargo_cu: float
    credits: int | None
    max_jumps: int | None
    max_systems: int | None = None
    max_age_days: float
    spaces: list[str] = Field(description="Spaces a station may be in, after the filters")
    allow_grayspace: bool = Field(description="Deprecated: Grayspace is in spaces")
    allow_serco: bool = Field(description="Deprecated: Serco is in spaces")
    sort: str
    from_station: int | None = Field(None, description="Set by from_station or buy_here")
    to_station: int | None = None
    types: str | None = None
    safe: bool = False


class RouteGroup(BaseModel):
    item_type_id: int
    item_name: str
    best: Route
    routes: list[Route] = Field(description="All of this item's routes, best first (best included)")


class AppliedFilters(BaseModel):
    """The shared filters used for an answer (docs/specs/shared-filters.md)."""

    char: str | None
    off: bool = Field(description="True when the request asked for filters=none")
    applied: Filters
    from_request: list[str] = Field(description="Filters this request overrode")
    updated_at: str | None = Field(description="When the stored filters were saved; null: defaults")


class Preferences(BaseModel):
    char: str | None
    filters: Filters
    stored: bool = Field(description="False: no filters saved yet, so the defaults apply")
    updated_at: str | None
    defaults: Filters


class RoutesResponse(BaseModel):
    params: RouteParamsOut
    routes: list[Route] = Field(description="Best first. With group=item: each item's best route")
    items: list[RouteGroup] | None = Field(None, description="Only with group=item")
    skipped: dict[str, int]
    filters: AppliedFilters


class ProducerRow(BaseModel):
    item_type_id: int
    item_name: str | None
    station: StationRef
    buy_price: int | None
    sell_price: int | None
    class_: str = Field(alias="class", description="produces (cheap), sells, pays a premium, buys")

    model_config = {"populate_by_name": True}


class ShortageList(BaseModel):
    station: StationRef
    observed_at: str = Field(description="When this list was first seen")
    last_seen_at: str = Field(description="When the station last showed it")
    items: list[str] = Field(description="Item names, in the order of the welcome screen")


class StockItem(BaseModel):
    inventory_id: int
    item_type_id: int | None
    item_name: str | None
    kind: str | None
    type: Literal["trade_goods", "ores", "gear"] = Field(
        description="trade_goods, ores or gear (ships, weapons, equipment)"
    )
    quantity: int | None
    location: StationRef
    unit_cost: int | None
    sell_price_here: int | None
    best_sell_price: int | None
    best_sell_at: StationRef | None


class StockpileResponse(BaseModel):
    char: str | None
    taken_at: str | None
    reason: str | None = None
    items: list[StockItem]
    totals: dict[str, int]
    filters: AppliedFilters | None = None


class LedgerTotals(BaseModel):
    spent_on_buys: int
    earned_from_sales: int
    other_credit_changes: int
    net_credits: int
    realized_profit: int
    sales_with_unknown_cost: int
    net_crystals: int = Field(description="Crystals received less crystals spent")
    by_category: dict[str, int] = Field(
        description="The change in credits by category: trade, ships, repairs, missions, "
        "donations and other. The totals of buys, sales and profit cover trade only"
    )


class LedgerEntry(BaseModel):
    ts: str
    kind: str = Field(
        description="buy, sell, ship repair (spent on docking), mission, donation (given with "
        "/givemoney) or other; crystals or payment (credits alone) when the game showed no "
        "transaction for it"
    )
    category: str = Field(description="trade, ships, repairs, missions, donations or other")
    mission: str | None = Field(description="The mission that was running when it paid")
    item_type_id: int | None
    item_name: str | None
    quantity: int | None
    unit_price: int | None
    unit_cost: int | None
    profit: int | None
    credits_change: int
    credits_after: int | None
    crystals_change: int = Field(
        description="Crystals received (or, negative, spent) with this change; 0 for none"
    )
    station: StationRef | None
    sector: str | None = Field(description='Where it happened, e.g. "Jallik D-4"')


class LedgerResponse(BaseModel):
    char: str | None
    from_: str | None = Field(alias="from")
    to: str | None
    totals: LedgerTotals
    transactions: list[LedgerEntry]

    model_config = {"populate_by_name": True}


class CargoItem(BaseModel):
    item_type_id: int | None
    item_name: str | None
    quantity: int | None
    unit_cost: int | None
    trade_good: bool = Field(
        description="Goods traded as cargo; false for the ship, weapons and equipment"
    )


class StateResponse(BaseModel):
    char: str | None
    docked: bool = Field(description="Docked at `station`, as far as the recorded events show")
    dock_kind: Literal["station", "capship"] | None = Field(
        description="What the last docking was at: a fixed station or a capital ship"
    )
    station: StationRef | None = Field(
        description="The station of the last docking. A capital ship has a name and no station_id"
    )
    station_space: str | None = Field(
        description="That station's space: Itani, Serco, UIT or Grayspace"
    )
    docked_at: str | None
    sector_id: int | None = Field(description="Where you are: the station's sector, or the last")
    sector: str | None = Field(description='Sector label, e.g. "Deneb K-5"')
    sector_since: str | None
    credits: int | None
    credits_at: str | None
    ship: str | None
    cargo_max: int | None
    cargo_used: int | None
    cargo: list[CargoItem] = Field(description="Goods in your ship, from the newest inventory")
    inventory_at: str | None


class FactionSummary(BaseModel):
    faction_id: int
    name: str
    full_name: str | None
    description: str | None
    standing: int | None = Field(
        description="Your standing as the game shows it, -1000 to 1000; null until recorded"
    )
    standing_word: str | None = Field(description='The game\'s word for it, e.g. "Admire"')
    standing_since: str | None = Field(description="When this standing was first recorded")
    stations: int = Field(description="How many stations it owns, as far as known")


class FactionStation(StationRef):
    station_type: str | None
    space: str | None


class FactionDetail(FactionSummary):
    station_list: list[FactionStation]


class LicenceLevel(BaseModel):
    licence: int
    name: str
    level: int
    xp: int | None = Field(description="Experience in total")
    xp_level: int | None = Field(description="The experience the current level took")
    xp_next: int | None = Field(description="The experience the next level takes")


class AchievementEntry(BaseModel):
    type: int
    level: int
    name: str | None
    title: str | None
    category: str | None
    progress: int | None
    goal: int | None = Field(description="What the next level takes; 0 when there is none")


class CharacterResponse(BaseModel):
    char: str | None
    checked_at: str | None = Field(
        description="When the plugin last saw a change; null until it has sent anything"
    )
    faction: str | None = Field(description="Your own nation")
    licences: list[LicenceLevel]
    standings: list[FactionSummary]
    achievements: list[AchievementEntry]


class GearItem(BaseModel):
    item_type_id: int
    name: str
    kind: str = Field(
        description="The game's kind: ship, lightweapon, heavyweapon, turretweapon, battery"
    )
    group: str | None = Field(
        description='The game\'s group, e.g. "Laser" or "MiningGun"; ships have none'
    )
    short_desc: str | None
    volume_cu: float | None
    mass_kg: float | None


class ShipInfo(BaseModel):
    type: str | None = Field(description='The game\'s own type, e.g. "Light Fighter"')
    ship_class: str | None = Field(description="Fighter, Assault, General or Hauler")
    why: str = Field(description="What decided the class")
    borderline: bool = Field(description="A number that decided is within 5% of the cut-off")
    cargo_cu: float | None
    fight_score: int | None = Field(
        description="0 to 100: average percentile among the ships seen, for acceleration, "
        "spin, turbo speed, weapon ports and armour"
    )


class ShipToFind(BaseModel):
    name: str
    maker: str | None = Field(description="A hint for where to look, from the wiki")


class ShipsToFind(BaseModel):
    seen: int = Field(description="Ships recorded, special editions included")
    expected: int
    missing: list[ShipToFind]


class GearSale(BaseModel):
    stations: int = Field(description="How many stations are known to sell it")
    buy_price: int | None = Field(
        description="The lowest price: at each station the one your character saw, "
        "else the last one another character saw"
    )
    buy_crystals: int | None = Field(description="Crystals charged on top at that station")
    station: StationRef | None = Field(description="The station with that price")
    last_seen_at: str | None
    yours: bool | None = Field(description="False when another character saw this price")


class GearSummary(GearItem, GearSale):
    ship: ShipInfo | None = Field(description="Null for equipment")
    met: bool | None = Field(
        description="Whether your character may use it from some known station; "
        "null when EVO cannot tell"
    )
    usable: GearSale = Field(description="The same, without the stations that would refuse you")


class GearStat(BaseModel):
    label: str | None = Field(description="Null for a line that is only text")
    text: str = Field(description='As the game writes it, e.g. "210 m/s"')
    number: float | None
    unit: str | None


class NeededLicence(BaseModel):
    licence: int
    name: str
    level: int
    have: int | None
    met: bool | None


class NeededStanding(BaseModel):
    faction_id: int | None
    name: str
    standing: int = Field(description="The least standing, -1000 to 1000")
    have: int | None
    met: bool | None


class NeededMission(BaseModel):
    name: str = Field(description="The game's internal name of the mission tree")
    level: int | None
    met: bool | None = Field(
        description="No until the game lets your character past it at a station that sells the item"
    )


class GearNeeds(BaseModel):
    licences: list[NeededLicence]
    standings: list[NeededStanding]
    missions: list[NeededMission]
    met: bool | None = Field(
        description="Whether your character may use it; null when EVO cannot tell, "
        "such as with a mission tree"
    )


class GearOffer(BaseModel):
    station: StationRef
    buy_price: int
    buy_crystals: int
    yours: bool = Field(description="False when only another character saw this price")
    locally_produced: bool | None
    last_seen_at: str
    needs: GearNeeds


class GearPrice(BaseModel):
    station: StationRef
    char: str
    standing: int | None = Field(
        description="The character's standing with the station's faction then, -1000 to 1000"
    )
    buy_price: int
    buy_crystals: int
    observed_at: str = Field(description="When this price was first seen with this standing")
    last_seen_at: str


class GearDetail(GearItem):
    ship: ShipInfo | None = Field(description="Null for equipment")
    stats: list[GearStat]
    story: str | None
    offers: list[GearOffer]
    prices: list[GearPrice] = Field(
        description="Every price seen, by character and standing, newest first"
    )


class GoodsItem(BaseModel):
    item_type_id: int
    name: str
    kind: str = Field(description="trade_goods or ores")
    category: str | None = Field(description="From the seed list, null if it is not in there")
    volume_cu: float | None
    mass_kg: float | None


class GoodsSummary(GoodsItem):
    buy_price: int | None = Field(description="The lowest price a station charges you")
    buy_observed_at: str | None
    buy_at: StationRef | None
    sell_price: int | None = Field(description="The highest price a station pays you")
    sell_observed_at: str | None
    sell_source: str | None = Field(description="dock, price_update or best_price")
    sell_at: StationRef | None


class GoodsPrice(BaseModel):
    station: StationRef
    buy_price: int | None
    buy_observed_at: str | None
    sell_price: int | None
    sell_observed_at: str | None
    sell_source: str | None = Field(description="dock, price_update or best_price")


class MissionItem(BaseModel):
    mission_id: int
    name: str
    type: str | None = Field(description="The game's category: combat, trade, mining, ...")
    station: StationRef | None = Field(description="Whose mission it is; null when not known")
    place: str | None = Field(description="The board's text, for a place EVO does not know")
    offers: int = Field(description="How many texts of it are on offer now")
    description: str | None = Field(description="The newest text")
    last_seen_at: str
    yours: bool = Field(description="Your character saw it on a board")


class MissionOffer(BaseModel):
    description: str
    char: str
    board: StationRef | None = Field(description="Where the board was read last")
    first_seen_at: str
    last_seen_at: str
    gone_at: str | None = Field(
        description="When the board no longer had it, or a convoy or battle went unseen for a day"
    )


class MissionDetail(MissionItem):
    offer_list: list[MissionOffer] = Field(description="On offer first, then the newest")


class GoodsDetail(GoodsItem):
    trade_xp: int | None
    description: str | None = Field(description="The game's text")
    prices: list[GoodsPrice]
