"""Pydantic models for protocol v1 (docs/protocol.md).

Phase 1 types: hello, docked, station_snapshot, sector_changed.
Phase 2 types: transaction, inventory_snapshot, best_price.
Protocol v2 (Phase 3) adds query: a question from a /evo command,
answered on the connection and never stored. Events stay valid as v1.
Protocol v3 (Phase 4) adds crystals: a payment that included crystals.
Protocol v4 (Phase 5) adds character (licences, standings, achievements),
station_info and item_details (ships, equipment and the texts of all goods),
and mission_board (the station's missions, from plugin 0.16.0).
Any other type gets a nack.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, TypeAdapter

SUPPORTED_VERSIONS = (1, 2, 3, 4)
QUERY_MIN_VERSION = 2
CRYSTALS_MIN_VERSION = 3
V4_TYPES = {"character", "station_info", "item_details", "mission_board"}


def _list_or_empty(value: Any) -> Any:
    # The plugin's Lua JSON encoder cannot tell an empty array from an empty
    # object, so an empty list arrives as {}.
    if isinstance(value, dict) and not value:
        return []
    return value


# Docked at a fixed station or in a capital ship; missing before plugin 0.10.0.
DockKind = Literal["station", "capship"]

LuaList = BeforeValidator(_list_or_empty)


class _Model(BaseModel):
    # Extra fields are kept, so a newer plugin can add fields without a nack.
    model_config = ConfigDict(extra="allow")


class SystemName(_Model):
    system_id: int
    name: str


class FactionInfo(_Model):
    faction_id: int
    name: str
    full_name: str | None = None
    description: str | None = None


class HelloPayload(_Model):
    plugin_version: str
    game_version: str | None = None
    # The game's SystemNames table, used to check the seed list's system IDs.
    systems: Annotated[list[SystemName], LuaList] = Field(default_factory=list)
    # The game's own list of factions, from plugin 0.12.0.
    factions: Annotated[list[FactionInfo], LuaList] = Field(default_factory=list)


class DockedPayload(_Model):
    station_id: int
    station_name: str
    sector_id: int
    system_id: int
    faction: int | None = None
    station_type: int | str | None = None
    # From plugin 0.10.0 (#42). A capship's station_id follows no formula.
    dock_kind: DockKind | None = None
    ship_type: str | None = None  # GetStationType, e.g. "trident"
    dynamic_economy: bool | None = None
    credits: int | None = None
    ship: str | None = None
    cargo_max: int | None = None
    cargo_used: int | None = None


class MerchItem(_Model):
    item_type_id: int
    name: str
    buy_price: int
    volume: float | None = None
    mass: float | None = None
    sortgroup: str | None = None


class SellableItem(_Model):
    inventory_id: int
    item_type_id: int
    name: str
    sell_price: int
    quantity: int | None = None
    location: int | None = None  # 0 = in the ship, else the station ID
    unit_cost: int | None = None


class StationSnapshotPayload(_Model):
    station_id: int
    dock_kind: DockKind | None = None
    reason: Literal["dock", "price_update"] = "dock"
    merch: Annotated[list[MerchItem], LuaList] = Field(default_factory=list)
    sellable: Annotated[list[SellableItem], LuaList] = Field(default_factory=list)
    desired: Annotated[list[str], LuaList] = Field(default_factory=list)


class SectorChangedPayload(_Model):
    from_sector_id: int | None = None
    to_sector_id: int
    system_id: int
    monitored_status: str | int | None = None


class TransactionPayload(_Model):
    # Built by the plugin from an INVENTORY_* event plus the change in
    # credits (api-findings pattern 8). Fields it could not work out are
    # left out, so only kind and credits_change are required.
    kind: Literal["buy", "sell", "other"]
    credits_change: int
    credits_after: int | None = None
    inventory_id: int | None = None
    item_type_id: int | None = None
    item_name: str | None = None
    quantity: int | None = None
    unit_price: int | None = None
    unit_cost: int | None = None  # what the player paid per unit, for sales
    station_id: int | None = None  # left out in a capital ship
    sector_id: int | None = None  # from plugin 0.10.0
    # "ships" when ships or equipment changed hands, from plugin 0.18.0.
    category: str | None = None


class InventoryItem(_Model):
    inventory_id: int
    item_type_id: int | None = None
    name: str | None = None
    quantity: int | None = None
    location: int | None = None  # 0 = in the ship, else the station ID
    unit_cost: int | None = None
    type: str | None = None  # "commodities", "ship", ... when the game says


class InventorySnapshotPayload(_Model):
    reason: Literal["login", "dock", "sync"] = "sync"
    items: Annotated[list[InventoryItem], LuaList] = Field(default_factory=list)


class BestPricePayload(_Model):
    # SYSTEM_BEST_PRICE: the best price for an item in the ship, in the current
    # system or (scope "universe", from plugin 0.8.0) anywhere. location_id is the game's sectorid * 100 + n; the plugin
    # converts it to station_id (api-findings pattern 3).
    scope: Literal["system", "universe"] = "system"
    price: int  # for the whole stack in the ship, not one unit
    station_id: int
    quantity: int | None = None  # the stack's size, from plugin 0.4.1
    location_id: int | None = None
    inventory_id: int | None = None
    item_type_id: int | None = None
    item_name: str | None = None
    system_id: int | None = None


class CrystalsPayload(_Model):
    # The game's messages "9,816c + 2<gem> added to your account." and
    # "3<gem> deducted from your account.", from a sale, a mission, another
    # reward or a purchase. The line does not say which. Negative = spent.
    # From plugin 0.11.0 also payments of credits alone, with crystals_change 0.
    crystals_change: int
    credits_change: int = 0  # the credits in the same line
    station_id: int | None = None  # where the player was docked
    sector_id: int | None = None
    event: str | None = None  # the game event that carried the line
    text: str | None = None  # the line itself; bytes that are not text as \ddd
    # From plugin 0.18.0, when the game's state tells: "mission" (received while
    # a mission runs, with its name) or "donation" (given with /givemoney).
    reason: str | None = None
    mission: str | None = None


class Licence(_Model):
    licence: int  # 1 combat, 2 light weapons, 3 heavy weapons, 4 trade, 5 mining
    level: int
    xp: int | None = None
    xp_level: int | None = None  # the experience the current level took
    xp_next: int | None = None  # the experience the next level takes


class Standing(_Model):
    faction_id: int
    standing: int  # 0 to 65535; the game shows it as -1000 to 1000
    word: str | None = None  # the game's word for it, e.g. "Admire"


class Achievement(_Model):
    type: int
    level: int
    name: str | None = None
    title: str | None = None
    category: str | None = None
    progress: int | None = None
    goal: int | None = None


class CharacterPayload(_Model):
    # Sent on docking and entering the game, when something changed.
    faction_id: int | None = None  # the character's own nation
    licences: Annotated[list[Licence], LuaList] = Field(default_factory=list)
    standings: Annotated[list[Standing], LuaList] = Field(default_factory=list)
    achievements: Annotated[list[Achievement], LuaList] = Field(default_factory=list)


class GearOffer(_Model):
    item_type_id: int
    name: str
    kind: str  # the game's merch type: ship, lightweapon, battery, ...
    buy_price: int
    buy_crystals: int | None = None
    locally_produced: bool | None = None
    # Licence levels by number, 0 for none. The game calls the rest prereqs:
    # {"factionstanding": {"9": [49151]}, "localstanding": [32768],
    #  "accomplishments": {"mentor": 3}} (api-findings pattern 21).
    needed_levels: Annotated[list[int], LuaList] = Field(default_factory=list)
    prereqs: Any = None
    # Since 0.15.0. Why this character may not buy it, licences aside: 12 a
    # mission, 14 standing; 0 when nothing stands in the way.
    cannot_buy_reason: int | None = None


class StationInfoPayload(_Model):
    station_id: int
    gear: Annotated[list[GearOffer], LuaList] = Field(default_factory=list)


class ItemDetail(_Model):
    item_type_id: int
    name: str
    kind: str
    sortgroup: str | None = None
    desc: str | None = None
    extendeddesc: str | None = None
    longdesc: str | None = None
    volume: float | None = None
    mass: float | None = None  # tonnes
    icon: str | None = None


class ItemDetailsPayload(_Model):
    items: Annotated[list[ItemDetail], LuaList] = Field(default_factory=list)


class BoardMission(_Model):
    name: Annotated[str, Field(min_length=1)]
    description: str | None = None
    icon: str | None = None  # names the category: images/icon_mission_combat.dds
    # Whose mission it is, "Odia Mining\nOdia C-2". Left out for the station
    # itself, and for missions of no station.
    place: str | None = None


class MissionBoardPayload(_Model):
    station_id: int  # where the board was read
    category: str | None = None  # what the board was set to show, e.g. "All"
    missions: Annotated[list[BoardMission], LuaList] = Field(default_factory=list)


class _Envelope(_Model):
    v: int
    id: Annotated[str, Field(min_length=1, max_length=100)]
    ts: int
    char: Annotated[str, Field(min_length=1, max_length=100)]
    plugin: str | None = None


class Hello(_Envelope):
    type: Literal["hello"]
    payload: HelloPayload


class Docked(_Envelope):
    type: Literal["docked"]
    payload: DockedPayload


class StationSnapshot(_Envelope):
    type: Literal["station_snapshot"]
    payload: StationSnapshotPayload


class SectorChanged(_Envelope):
    type: Literal["sector_changed"]
    payload: SectorChangedPayload


class Transaction(_Envelope):
    type: Literal["transaction"]
    payload: TransactionPayload


class InventorySnapshot(_Envelope):
    type: Literal["inventory_snapshot"]
    payload: InventorySnapshotPayload


class BestPrice(_Envelope):
    type: Literal["best_price"]
    payload: BestPricePayload


class Crystals(_Envelope):
    type: Literal["crystals"]
    payload: CrystalsPayload


class Character(_Envelope):
    type: Literal["character"]
    payload: CharacterPayload


class StationInfo(_Envelope):
    type: Literal["station_info"]
    payload: StationInfoPayload


class ItemDetails(_Envelope):
    type: Literal["item_details"]
    payload: ItemDetailsPayload


class MissionBoard(_Envelope):
    type: Literal["mission_board"]
    payload: MissionBoardPayload


Message = Annotated[
    Hello
    | Docked
    | StationSnapshot
    | SectorChanged
    | Transaction
    | InventorySnapshot
    | BestPrice
    | Crystals
    | Character
    | StationInfo
    | ItemDetails
    | MissionBoard,
    Field(discriminator="type"),
]
message_adapter: TypeAdapter[Message] = TypeAdapter(Message)


class HeldItem(_Model):
    item_type_id: int | None = None
    name: str | None = None
    quantity: int | None = None
    unit_cost: int | None = None
    location: int | None = None  # 0 = in the ship, else the station ID


class QueryContext(_Model):
    """Where the player is and what they carry, as the plugin sees it now."""

    docked: bool = False
    station_id: int | None = None  # left out in a capital ship
    dock_kind: DockKind | None = None  # from plugin 0.10.0
    sector_id: int | None = None
    credits: int | None = None
    cargo_max: int | None = None
    cargo_used: int | None = None
    held: Annotated[list[HeldItem], LuaList] = Field(default_factory=list)
    max_price_age_days: float | None = None
    allow_grayspace: bool = False
    allow_serco: bool = False


class QueryPayload(_Model):
    name: Annotated[str, Field(min_length=1, max_length=40)]
    args: Annotated[list[str], LuaList] = Field(default_factory=list)
    context: QueryContext = Field(default_factory=QueryContext)


class Query(_Envelope):
    type: Literal["query"]
    payload: QueryPayload


query_adapter: TypeAdapter[Query] = TypeAdapter(Query)


class MessageError(ValueError):
    """A line that cannot be accepted. msg_id is set when the line had one."""

    def __init__(self, reason: str, msg_id: str | None = None):
        super().__init__(reason)
        self.reason = reason
        self.msg_id = msg_id


def parse_message(data: Any) -> Message | Query:
    """Validate one decoded JSON line. Raises MessageError."""
    if not isinstance(data, dict):
        raise MessageError("message is not a JSON object")
    msg_id = data.get("id") if isinstance(data.get("id"), str) else None
    if data.get("v") not in SUPPORTED_VERSIONS:
        raise MessageError(f"unsupported protocol version: {data.get('v')!r}", msg_id)
    try:
        if data.get("type") == "query":
            if data["v"] < QUERY_MIN_VERSION:
                raise MessageError("query needs protocol v2", msg_id)
            return query_adapter.validate_python(data)
        if data.get("type") == "crystals" and data["v"] < CRYSTALS_MIN_VERSION:
            raise MessageError("crystals needs protocol v3", msg_id)
        if data.get("type") in V4_TYPES and data["v"] < 4:
            raise MessageError(f"{data['type']} needs protocol v4", msg_id)
        return message_adapter.validate_python(data)
    except ValueError as exc:
        first = exc.errors()[0] if hasattr(exc, "errors") else None
        if first:
            where = ".".join(str(p) for p in first["loc"])
            reason = f"{where}: {first['msg']}"
        else:
            reason = str(exc)
        raise MessageError(reason, msg_id) from exc
