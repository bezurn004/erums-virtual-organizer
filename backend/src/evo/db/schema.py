"""Database tables (SQLAlchemy Core).

The Alembic migrations in migrations/versions create these tables; keep the
two in step. Every table keys on the game's own IDs (decision 0006).
"""

from __future__ import annotations

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Integer,
    MetaData,
    PrimaryKeyConstraint,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData()

# Every message as it arrived. Append-only: never updated or deleted.
raw_events = Table(
    "raw_events",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("msg_id", Text, nullable=False, unique=True),
    Column("type", Text, nullable=False),
    Column("char", Text, nullable=False),
    Column("protocol_v", Integer, nullable=False),
    Column("plugin_version", Text),
    Column("ts", DateTime(timezone=True), nullable=False),
    Column("received_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("message", JSONB, nullable=False),
)

characters = Table(
    "characters",
    metadata,
    Column("char", Text, primary_key=True),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

systems = Table(
    "systems",
    metadata,
    Column("system_id", Integer, primary_key=True, autoincrement=False),
    Column("name", Text, nullable=False, unique=True),
    Column("space", Text),  # Itani, UIT, Serco, Grayspace
    Column("confirmed_at", DateTime(timezone=True)),  # set when the game's list agrees
    # Place on a rough universe map (migration 0004): 0-78 across, 0-47 down,
    # origin top left. From the seed list; for drawing a map, not distances.
    Column("map_x", Integer),
    Column("map_y", Integer),
)

# Which systems border each other (migration 0004), from the seed list.
# Stored once per pair with system_a_id < system_b_id; a jump goes both ways.
system_links = Table(
    "system_links",
    metadata,
    Column("system_a_id", Integer, nullable=False),
    Column("system_b_id", Integer, nullable=False),
    PrimaryKeyConstraint("system_a_id", "system_b_id"),
)

sectors = Table(
    "sectors",
    metadata,
    Column("sector_id", Integer, primary_key=True, autoincrement=False),
    Column("system_id", Integer, nullable=False),
    Column("grid", Text, nullable=False),  # e.g. "K-5"
    Column("monitored_status", Text),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

sector_links = Table(
    "sector_links",
    metadata,
    Column("from_sector_id", Integer, nullable=False),
    Column("to_sector_id", Integer, nullable=False),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
    Column("times_seen", Integer, nullable=False, server_default="1"),
    PrimaryKeyConstraint("from_sector_id", "to_sector_id"),
)

stations = Table(
    "stations",
    metadata,
    Column("station_id", Integer, primary_key=True, autoincrement=False),
    Column("name", Text, nullable=False),
    Column("sector_id", Integer, nullable=False),
    Column("system_id", Integer, nullable=False),
    Column("station_type", Text),  # from the seed list, e.g. "Mining"
    Column("faction", Text),  # from the seed list, e.g. "Itani"
    Column("faction_id", Integer),  # from the game (GetStationFaction)
    Column("from_seed", Boolean, nullable=False, server_default="false"),
    Column("seed_name", Text),  # the seed list's name, kept if the game's differs
    Column("confirmed_at", DateTime(timezone=True)),  # first dock
    Column("last_docked_at", DateTime(timezone=True)),
    Column("dynamic_economy", Boolean),  # migration 0009; null until docked with 0.10.0
)

commodities = Table(
    "commodities",
    metadata,
    Column("item_name", Text, primary_key=True),
    Column("item_type_id", BigInteger, unique=True),  # merch itemid; filled in by the plugin
    Column("class", Text),
    Column("volume_cu", Float),
    Column("mass_kg", Float),
    Column("trade_xp", Integer),
    Column("description", Text),  # migration 0013; from the game
    Column("from_seed", Boolean, nullable=False, server_default="false"),
)

# The core time series: one row per item per station snapshot.
price_observations = Table(
    "price_observations",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("station_id", Integer, ForeignKey("stations.station_id"), nullable=False),
    Column("item_type_id", BigInteger, ForeignKey("commodities.item_type_id"), nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
    Column("buy_price", Integer),  # what the station charges the player
    Column("sell_price", Integer),  # what the station pays the player
    Column("source", Text, nullable=False),  # dock | price_update
    Column("char", Text, nullable=False),
    Column("msg_id", Text, ForeignKey("raw_events.msg_id"), nullable=False),
    Index("ix_price_obs_station_item_time", "station_id", "item_type_id", "observed_at"),
    Index("ix_price_obs_item_time", "item_type_id", "observed_at"),
)

# The "reserves running low" list of a station, stored once per change
# (api-findings pattern 10). A list is the rows sharing a msg_id, and a
# station's current list is the one with the highest id.
desired_items = Table(
    "desired_items",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("observed_at", DateTime(timezone=True), nullable=False),
    Column("rank", Integer, nullable=False),
    Column("item_name", Text, nullable=False),
    Column("msg_id", Text, ForeignKey("raw_events.msg_id"), nullable=False),
    # Migration 0011.
    Column("station_id", Integer, ForeignKey("stations.station_id"), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    Index("ix_desired_items_station", "station_id", "id"),
)

# Phase 2 (migration 0002) ---------------------------------------------------

# SYSTEM_BEST_PRICE: other stations' sell prices, seen without docking
# there: the best in the system you were in and, since 0.8.0, in the universe. item_type_id is null when neither the plugin nor the commodity
# list could name the item type.
best_price_observations = Table(
    "best_price_observations",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("observed_at", DateTime(timezone=True), nullable=False),
    Column("system_id", Integer),
    Column("station_id", Integer, nullable=False),
    Column("item_type_id", BigInteger),
    Column("item_name", Text),
    Column("price", Integer, nullable=False),  # per unit: what that station pays (a sell_price)
    Column("quantity", Integer),  # stack size the game priced; null before plugin 0.4.1
    Column("total_price", Integer),  # the game's number, for the whole stack
    Column("scope", Text, nullable=False, server_default="system"),  # system | universe (0006)
    Column("char", Text, nullable=False),
    Column("msg_id", Text, ForeignKey("raw_events.msg_id"), nullable=False),
    Index("ix_best_price_station_item_time", "station_id", "item_type_id", "observed_at"),
)

# The ledger: one row per trade the plugin worked out.
transactions = Table(
    "transactions",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("char", Text, nullable=False),
    Column("ts", DateTime(timezone=True), nullable=False),
    Column("kind", Text, nullable=False),  # buy | sell | other
    Column("station_id", Integer),
    Column("inventory_id", BigInteger),
    Column("item_type_id", BigInteger),
    Column("item_name", Text),
    Column("quantity", Integer),
    Column("unit_price", Integer),
    Column("unit_cost", Integer),  # price paid per unit, known for sales
    Column("credits_change", BigInteger, nullable=False),
    Column("credits_after", BigInteger),
    Column("sector_id", Integer),  # migration 0009; where you were, also in a capital ship
    Column("category", Text),  # migration 0016; "ships" when the plugin knew
    Column("msg_id", Text, ForeignKey("raw_events.msg_id"), nullable=False),
    Index("ix_transactions_char_ts", "char", "ts"),
)

# Crystals, the game's second currency (migration 0006): one row per payment
# or purchase that included them and, since 0.11.0, payments of credits alone
# (crystals_change 0, #63). They are matched to a transaction by the
# credits in the same payment (data.ledger_data).
crystal_changes = Table(
    "crystal_changes",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("char", Text, nullable=False),
    Column("ts", DateTime(timezone=True), nullable=False),
    Column("crystals_change", Integer, nullable=False),
    Column("credits_change", BigInteger, nullable=False),
    Column("station_id", Integer),
    Column("sector_id", Integer),
    Column("text", Text),
    Column("reason", Text),  # migration 0016; "mission" | "donation" when known
    Column("mission", Text),  # the name of the mission that was running
    Column("msg_id", Text, ForeignKey("raw_events.msg_id"), nullable=False),
    Index("ix_crystal_changes_char_ts", "char", "ts"),
)

# One row per inventory_snapshot message; its items are below. The newest
# snapshot per character is the current stockpile.
inventory_snapshots = Table(
    "inventory_snapshots",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("char", Text, nullable=False),
    Column("taken_at", DateTime(timezone=True), nullable=False),
    Column("reason", Text, nullable=False),  # login | dock | sync
    Column("msg_id", Text, ForeignKey("raw_events.msg_id"), nullable=False),
    Index("ix_inventory_snapshots_char_time", "char", "taken_at"),
)

inventory_items = Table(
    "inventory_items",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column(
        "snapshot_id",
        BigInteger,
        ForeignKey("inventory_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("inventory_id", BigInteger, nullable=False),
    Column("item_type_id", BigInteger),
    Column("item_name", Text),
    Column("item_kind", Text),  # the game's type, e.g. "commodities"
    Column("quantity", Integer),
    Column("location_station_id", Integer),  # null = in the ship
    Column("unit_cost", Integer),
    Index("ix_inventory_items_snapshot", "snapshot_id"),
)

# The player's shared filters, one row per character (migration 0005,
# docs/specs/shared-filters.md). Written by the API, not by ingest.
preferences = Table(
    "preferences",
    metadata,
    Column("char", Text, primary_key=True),
    Column("filters", JSONB, nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)

# Phase 5 (migration 0012) ---------------------------------------------------

# The game's factions, from hello: nations, corporations, the Hive.
factions = Table(
    "factions",
    metadata,
    Column("faction_id", Integer, primary_key=True, autoincrement=False),
    Column("name", Text, nullable=False),
    Column("full_name", Text),
    Column("description", Text),
)

# Licences and standings: one row per change, so the newest row is the current
# value and the older ones show how it grew.
character_licences = Table(
    "character_licences",
    metadata,
    Column("char", Text, nullable=False),
    Column("licence", Integer, nullable=False),  # 1 to 5, data.LICENCE_NAMES
    Column("observed_at", DateTime(timezone=True), nullable=False),
    Column("level", Integer, nullable=False),
    Column("xp", Integer),
    Column("xp_level", Integer),  # the experience the current level took
    Column("xp_next", Integer),  # the experience the next level takes
    PrimaryKeyConstraint("char", "licence", "observed_at"),
)

character_standings = Table(
    "character_standings",
    metadata,
    Column("char", Text, nullable=False),
    Column("faction_id", Integer, nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
    Column("standing", Integer, nullable=False),  # 0 to 65535
    Column("word", Text),  # the game's word for it
    PrimaryKeyConstraint("char", "faction_id", "observed_at"),
)

# Achievements: the newest list only.
character_achievements = Table(
    "character_achievements",
    metadata,
    Column("char", Text, nullable=False),
    Column("type", Integer, nullable=False),
    Column("level", Integer, nullable=False),
    Column("name", Text),
    Column("title", Text),
    Column("category", Text),
    Column("progress", BigInteger),
    Column("goal", BigInteger),
    PrimaryKeyConstraint("char", "type"),
)

# Ships and equipment (migration 0013): what each one is. The texts are kept as
# the game gives them; evo.gear reads the statistics out of them.
gear = Table(
    "gear",
    metadata,
    Column("item_type_id", BigInteger, primary_key=True, autoincrement=False),
    Column("name", Text, nullable=False),
    Column("kind", Text, nullable=False),  # ship, lightweapon, heavyweapon, battery, ...
    Column("sortgroup", Text),
    Column("short_desc", Text),
    Column("extended_desc", Text),
    Column("long_desc", Text),
    Column("volume_cu", Float),
    Column("mass_kg", Float),
    Column("icon", Text),
    Column("first_seen", DateTime(timezone=True), nullable=False),
    Column("last_seen", DateTime(timezone=True), nullable=False),
)

# Where they are sold: one row per change of price or requirements. The newest
# row of a station and item is current, unless gone_at says the station
# stopped selling it.
gear_offers = Table(
    "gear_offers",
    metadata,
    Column("station_id", Integer, ForeignKey("stations.station_id"), nullable=False),
    Column("item_type_id", BigInteger, ForeignKey("gear.item_type_id"), nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    Column("gone_at", DateTime(timezone=True)),
    Column("buy_price", BigInteger, nullable=False),  # what the station charges
    Column("buy_crystals", Integer, nullable=False, server_default="0"),
    Column("locally_produced", Boolean),
    Column("needed_levels", JSONB, nullable=False),  # five licence levels, 0 for none
    Column("prereqs", JSONB, nullable=False),
    Column("char", Text, nullable=False),
    PrimaryKeyConstraint("station_id", "item_type_id", "observed_at"),
    Index("ix_gear_offers_item", "item_type_id"),
)

# What each character was charged, with their standing with the station's
# faction then (issue #78, migration 0014): one row per change. gear_offers
# says what is sold and what it asks for; this says at what price, for whom.
gear_prices = Table(
    "gear_prices",
    metadata,
    Column("station_id", Integer, ForeignKey("stations.station_id"), nullable=False),
    Column("item_type_id", BigInteger, ForeignKey("gear.item_type_id"), nullable=False),
    Column("char", Text, nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    Column("buy_price", BigInteger, nullable=False),
    Column("buy_crystals", Integer, nullable=False, server_default="0"),
    Column("standing", Integer),  # 0 to 65535, null when not known
    # The game's cannotbuyreason: 12 a mission, 14 standing, 0 none of them;
    # null from plugins before 0.15.0, which did not send it.
    Column("cannot_buy_reason", Integer),
    PrimaryKeyConstraint("station_id", "item_type_id", "char", "observed_at"),
    Index("ix_gear_prices_item", "item_type_id"),
)

# Missions from the Mission Board (migration 0015). A mission is a name at a
# station; station_id is null when the board does not say whose it is (races,
# convoys), place holds the board's text when it matches no known sector.
missions = Table(
    "missions",
    metadata,
    Column("mission_id", Integer, Identity(), primary_key=True),
    Column("station_id", Integer, ForeignKey("stations.station_id")),
    Column("place", Text, nullable=False, server_default=""),
    Column("name", Text, nullable=False),
    Column("type", Text),  # the game's category, from the icon
    Column("first_seen_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint(
        "station_id", "place", "name", name="uq_missions", postgresql_nulls_not_distinct=True
    ),
)

# What a mission offered: its description, with the amounts and targets in it.
# One row per text and character; gone_at once a full board no longer has it.
mission_offers = Table(
    "mission_offers",
    metadata,
    Column("mission_id", Integer, ForeignKey("missions.mission_id"), nullable=False),
    Column("description", Text, nullable=False),
    Column("char", Text, nullable=False),
    # Where the board was read last, which need not be the mission's station.
    Column("board_station_id", Integer, ForeignKey("stations.station_id")),
    Column("first_seen_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    Column("gone_at", DateTime(timezone=True)),
    PrimaryKeyConstraint("mission_id", "description", "char"),
)

# Views. Kept in their own MetaData so Alembic does not try to create them
# as tables; migration 0002 creates them.
views = MetaData()

latest_prices = Table(
    "latest_prices",
    views,
    Column("station_id", Integer),
    Column("item_type_id", BigInteger),
    Column("buy_price", Integer),
    Column("buy_observed_at", DateTime(timezone=True)),
    Column("sell_price", Integer),
    Column("sell_observed_at", DateTime(timezone=True)),
    Column("sell_source", Text),  # dock | price_update | best_price
)
