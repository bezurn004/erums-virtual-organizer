"""Ship classes and scores (docs/specs/entity-data.md, "Ship class and type").

wiki_ships.csv is the wiki's table of 72 ships, with the class each should get.
"""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

import pytest
from conftest import REPO

from evo.gear import read_texts
from evo.ships import Ship, classify, fight_scores, read_overrides, ship_type, still_to_find

SEED = REPO / "db-batch" / "seed"
with open(Path(__file__).parent / "wiki_ships.csv", newline="") as f:
    WIKI = list(csv.DictReader(f))


def ship(r: dict) -> Ship:
    ports = [f"{r[k]} {k.title()}" for k in ("small", "large") if r[k] != "0"]
    text = (
        f"Armor: {r['armor']}/{r['armor']}\nCargo Capacity: {r['cargo']} cu\n"
        f"Weapons: {', '.join(ports) or 'None'}\nMass: {r['mass']} kg\nThrust: {r['thrust']} N\n"
        f"Spin Torque: {r['spin']} Nm\nTurbo Top Speed: {r['turbo_speed']} m/s"
    )
    return Ship(r["name"], read_texts(text, None)[0], [int(n) for n in r["levels"].split("/")])


FLEET = {r["name"]: ship(r) for r in WIKI}


@pytest.mark.parametrize("r", WIKI, ids=lambda r: r["name"])
def test_class_of_every_ship_on_the_wiki(r):
    assert classify(FLEET[r["name"]])["ship_class"] == r["class"]


def test_close_calls_are_marked():
    assert Counter(r["class"] for r in WIKI) == {
        "Fighter": 22,
        "Assault": 16,
        "General": 18,
        "Hauler": 16,
    }
    close = {n for n, s in FLEET.items() if classify(s)["borderline"]}
    assert close == {
        "Corvus Greyhound",  # 5,000 kg
        "Warthog Territorial Defender",  # 5,300 kg
        "Atlas X",  # 1.30 Nm per tonne
        "Marauder Rev B",  # 1.35
    }


def test_a_ship_put_in_a_class_by_hand_or_without_numbers():
    vulture = FLEET["Vulture"]
    assert classify(vulture, {"vulture": "General"}) == {
        "ship_class": "General",
        "why": "chosen by hand",
        "borderline": False,
    }
    assert classify(Ship("Mystery", [], []))["ship_class"] is None
    assert all(
        c in ("Fighter", "Assault", "General", "Hauler") for c in read_overrides(SEED).values()
    )


def test_fight_scores_rank_the_fleet():
    scores = fight_scores(FLEET)
    assert len(scores) == 72 and all(0 <= s <= 100 for s in scores.values())
    assert scores["Valkyrie Vigilant"] > scores["Vulture"] > scores["Atlas"]
    assert scores["Behemoth XC"] == min(scores.values())
    # A ship with a number missing has no score, and does not spoil the others.
    assert "Mystery" not in fight_scores({**FLEET, "Mystery": Ship("Mystery", [], [])})


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Vulture Light Fighter - Anniversary Edition", "Light Fighter"),
        ("Centurion Light Fighter (Cargo Transport Variant)", "Light Fighter"),
        ("Government-issued EC-89 fighter/transport", "Fighter/Transport"),
        ("Corvus Greyhound Warthog Interceptor", "Interceptor"),
        ("Hornet Heavy Attack Ship", "Heavy Attack Ship"),
        ("Atlas Medium Transport (Upgraded)", "Medium Transport"),
        ("Revenant Assault/Transport", "Assault/Transport"),
        ("Valkyrie Advanced Fighter (Armored Variant)", "Advanced Fighter"),
        ("Valkyrie X-1 Prototype Test Fighter", "Prototype Test Fighter"),
        ("Behemoth Transport", "Transport"),
        ("Something new", None),
        (None, None),
    ],
)
def test_the_games_own_type(text, expected):
    assert ship_type(text) == expected


def test_ships_still_to_find():
    count, missing = still_to_find(SEED, [])
    assert count == 75 and len(missing) == 75
    # The words count, not their order or capitals.
    _, missing = still_to_find(SEED, ["VULTURE Guardian", "Orion Convoy Hornet"])
    names = {m["name"] for m in missing}
    assert "Vulture Guardian" not in names and "Vulture" in names and len(names) == 74
