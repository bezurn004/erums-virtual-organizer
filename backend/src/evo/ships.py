"""Which class a ship is in, and how good a fighter it is.

The rules and how they were chosen: docs/specs/entity-data.md, "Ship class and
type". They read the game's own numbers: the licences a ship asks for, and its
statistics. Nothing here is stored, so a changed rule applies to every ship.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

CLASSES = ("Fighter", "Assault", "General", "Hauler")

COMBAT_SHARE = 0.9
SMALL_HOLD_CU = 15
LARGE_HOLD_CU = 30
FIGHTER_KG = 5200
SPIN_PER_TONNE = 1.33
CLOSE = 0.05  # within 5% of a cut-off that decided: borderline

WEAPON_POINTS = {"small": 1.0, "large": 1.5, "turret": 1.2}


@dataclass
class Ship:
    name: str
    stats: list[dict]  # evo.gear.read_texts
    levels: list[int]  # combat, light weapons, heavy weapons, trade, mining
    mass_kg: float | None = None
    numbers: dict[str, float] = field(init=False)

    def __post_init__(self):
        self.numbers = {s["label"]: s["number"] for s in self.stats if s["number"] is not None}
        self.numbers.setdefault("Mass", self.mass_kg or 0)

    def number(self, label: str) -> float | None:
        return self.numbers.get(label)

    @property
    def cargo_cu(self) -> float | None:
        return self.number("Cargo Capacity")

    @property
    def spin_per_tonne(self) -> float | None:
        spin, mass = self.number("Spin Torque"), self.number("Mass")
        return spin / mass * 1000 if spin is not None and mass else None

    @property
    def weapon_score(self) -> float:
        ports = next((s["text"] for s in self.stats if s["label"] == "Weapons"), "")
        return sum(
            int(n) * WEAPON_POINTS.get(kind.lower(), 1.0)
            for n, kind in re.findall(r"(\d+) ([A-Za-z]+)", ports)
        )

    @property
    def acceleration(self) -> float | None:
        thrust, mass = self.number("Thrust"), self.number("Mass")
        return thrust / mass if thrust is not None and mass else None


def _close(value: float, limit: float) -> bool:
    return abs(value - limit) <= CLOSE * limit


def classify(ship: Ship, overrides: dict[str, str] | None = None) -> dict:
    """The class, why, and whether it was a close call.

    ship_class is None when the game's texts lack a number the rules need.
    """

    def is_(ship_class: str | None, why: str, borderline: bool = False) -> dict:
        return {"ship_class": ship_class, "why": why, "borderline": borderline}

    chosen = (overrides or {}).get(ship.name.lower())
    if chosen:
        return is_(chosen, "chosen by hand")
    if ship.name.upper().startswith("EC-"):
        return is_("General", "EC family")
    cargo, mass, spin = ship.cargo_cu, ship.number("Mass"), ship.spin_per_tonne
    if cargo is None or not mass:
        return is_(None, "its cargo or mass is not known")
    levels = [*ship.levels, 0, 0, 0, 0, 0][:5]
    if levels[4] and cargo >= SMALL_HOLD_CU:
        return is_("Hauler", f"asks for a mining licence and holds {cargo:g} cu")
    fighting, total = sum(levels[:3]), sum(levels)
    for_combat = total > 0 and fighting / total >= COMBAT_SHARE
    if for_combat or cargo < SMALL_HOLD_CU:
        reason = "its licences are for combat" if for_combat else f"holds only {cargo:g} cu"
        return is_(
            "Fighter" if mass <= FIGHTER_KG else "Assault",
            f"{reason}, and it weighs {mass:,.0f} kg",
            _close(mass, FIGHTER_KG),
        )
    if cargo >= LARGE_HOLD_CU and spin is not None:
        close = _close(spin, SPIN_PER_TONNE)
        if spin < SPIN_PER_TONNE:
            return is_("Hauler", f"holds {cargo:g} cu and turns slowly for its mass", close)
        return is_("General", f"holds {cargo:g} cu but turns quickly for its mass", close)
    return is_("General", "neither built for combat nor for large loads")


def _percentiles(values: dict[int, float | None]) -> dict[int, float]:
    known = [v for v in values.values() if v is not None]
    return {
        k: 100 * sum((x < v) + 0.5 * (x == v) for x in known) / len(known)
        for k, v in values.items()
        if v is not None
    }


def fight_scores(ships: dict[int, Ship]) -> dict[int, int]:
    """0 to 100: the ship's average percentile among these for acceleration,
    spin for its mass, turbo speed, weapon ports and armour."""
    measures = [
        lambda s: s.acceleration,
        lambda s: s.spin_per_tonne,
        lambda s: s.number("Turbo Top Speed"),
        lambda s: s.weapon_score,
        lambda s: s.number("Armor"),
    ]
    ranks = [_percentiles({k: m(s) for k, s in ships.items()}) for m in measures]
    return {
        k: round(sum(r[k] for r in ranks) / len(ranks)) for k in ships if all(k in r for r in ranks)
    }


def ship_type(short_desc: str | None) -> str | None:
    """The game's own type: "Vulture Light Fighter (MkII)" gives Light Fighter.

    None when the text names no type we know.
    """
    # "(Cargo Transport Variant)" is the edition, not the type.
    found = _TYPE.search(re.sub(r"\s*\(.*?\)", "", short_desc or ""))
    return found[0].title() if found else None


_TYPE = re.compile(
    r"((light|medium|heavy|advanced|small)\s+)?(prototype test\s+)?"
    r"((attack|support) ship|(fighter|assault)/transport|fighter|interceptor|transport)\b",
    re.IGNORECASE,
)


def _rows(seed_dir: Path, name: str) -> list[dict[str, str]]:
    path = seed_dir / name
    if not path.is_file():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_overrides(seed_dir: Path) -> dict[str, str]:
    """ship_class_overrides.csv: ships put in a class by hand."""
    return {
        r["name"].strip().lower(): r["class"].strip()
        for r in _rows(seed_dir, "ship_class_overrides.csv")
        if r["class"].strip() in CLASSES
    }


def _words(name: str) -> frozenset[str]:
    return frozenset(re.findall(r"[a-z0-9-]*[a-z0-9]", name.lower()))


def still_to_find(seed_dir: Path, seen: Iterable[str]) -> tuple[int, list[dict]]:
    """How many ships expected_ships.csv lists, and those not seen yet.

    Names are compared by their words, as the wiki orders them differently.
    """
    known = {_words(n) for n in seen}
    expected = _rows(seed_dir, "expected_ships.csv")
    missing = [
        {"name": r["name"], "maker": r["maker"] or None}
        for r in expected
        if _words(r["name"]) not in known
    ]
    return len(expected), missing
