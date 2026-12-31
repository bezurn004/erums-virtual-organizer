"""Producer map and ledger totals: pure functions, tested with fixed data."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Container, Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import combinations
from statistics import median

# A station counts as cheap when its price is at most this share of the
# median price for that item, and as paying a premium when it pays at
# least PREMIUM times the median.
CHEAP = 0.9
PREMIUM = 1.1


@dataclass(frozen=True)
class MarketRow:
    station_id: int
    item_type_id: int
    buy_price: int | None  # what the station charges
    sell_price: int | None  # what the station pays


def classify(rows: Iterable[MarketRow]) -> list[tuple[MarketRow, str]]:
    """Class each station and item from its latest prices.

    - "produces (cheap)": the station sells the item at or below 90% of the
      median selling price, or is the only station seen selling it
    - "sells": the station sells it at an ordinary price
    - "pays a premium": the station does not sell the item and pays at
      least 110% of the median price stations pay for it
    - "buys": the station pays an ordinary price for it
    """
    rows = list(rows)
    buy_prices: dict[int, list[int]] = {}
    sell_prices: dict[int, list[int]] = {}
    for r in rows:
        if r.buy_price:
            buy_prices.setdefault(r.item_type_id, []).append(r.buy_price)
        if r.sell_price:
            sell_prices.setdefault(r.item_type_id, []).append(r.sell_price)

    out = []
    for r in rows:
        if r.buy_price:
            prices = buy_prices[r.item_type_id]
            cheap = len(prices) == 1 or r.buy_price <= CHEAP * median(prices)
            out.append((r, "produces (cheap)" if cheap else "sells"))
        elif r.sell_price:
            prices = sell_prices[r.item_type_id]
            premium = len(prices) > 1 and r.sell_price >= PREMIUM * median(prices)
            out.append((r, "pays a premium" if premium else "buys"))
    return out


@dataclass(frozen=True)
class Trade:
    kind: str  # buy | sell | other
    quantity: int | None
    unit_price: int | None
    unit_cost: int | None
    credits_change: int


@dataclass(frozen=True)
class CrystalPayment:
    ts: datetime
    crystals: int
    credits: int  # the credits in the same payment
    reason: str | None = None  # "mission" or "donation", when the plugin knew
    mission: str | None = None


# The game's payment line and the trade it belongs to arrive together; the
# seconds allow for either coming first.
PAYMENT_WINDOW = timedelta(seconds=10)
# Automatic repairs are paid within this time of docking.
DOCK_WINDOW = timedelta(seconds=5)
# At most this many payments are tried as parts of one transaction.
MOST_MIXED = 8


def match_crystals(
    trades: Sequence[tuple[datetime, int]], payments: Sequence[CrystalPayment]
) -> tuple[dict[int, int], list[int]]:
    """Find the ledger row each payment belongs to.

    trades holds (time, change in credits), oldest first. A payment belongs to
    the nearest trade within PAYMENT_WINDOW with the same change in credits.
    Returns the payment's index by trade index, and the indexes of the payments that match
    no trade.
    """
    times = [ts for ts, _ in trades]
    matched: dict[int, int] = {}
    alone: list[int] = []
    for n, p in enumerate(payments):
        near = [
            (abs(trades[i][0] - p.ts), i)
            for i in _near(times, p.ts)
            if i not in matched and p.credits != 0 and trades[i][1] == p.credits
        ]
        if near:
            matched[min(near)[1]] = n
        else:
            alone.append(n)
    return matched, alone


def _near(times: Sequence[datetime], ts: datetime) -> range:
    """The indexes of the sorted times within PAYMENT_WINDOW of ts."""
    return range(bisect_left(times, ts - PAYMENT_WINDOW), bisect_right(times, ts + PAYMENT_WINDOW))


def split_mixed(
    mixed: Iterable[tuple[int, datetime, int]], payments: Sequence[CrystalPayment], alone: list[int]
) -> dict[int, list[int]]:
    """Find the transactions that are several payments added together.

    On docking a mission can pay and the ship can be repaired at once; the game
    then shows one transaction with the difference. mixed holds (trade index,
    time, change in credits) of transactions that are no trade and match no
    payment; alone the indexes of the payments that match no trade. Returns the
    payments by trade index. Their messages give the full amounts.
    """
    free = list(alone)
    split: dict[int, list[int]] = {}
    for i, ts, change in mixed:
        near = [
            n for n in free if payments[n].credits and abs(payments[n].ts - ts) <= PAYMENT_WINDOW
        ]
        near = sorted(near, key=lambda n: abs(payments[n].ts - ts))[:MOST_MIXED]
        parts = next(
            (
                list(some)
                for size in range(2, len(near) + 1)
                for some in combinations(near, size)
                if sum(payments[n].credits for n in some) == change
            ),
            None,
        )
        if parts:
            split[i] = parts
            free = [n for n in free if n not in parts]
    return split


def is_repair(ts: datetime, credits: int, docks: Sequence[datetime]) -> bool:
    """Whether credits were spent on repairs, by themselves, on docking.

    The game does not say what a payment is for. Anything spent within seconds
    of docking that bought nothing is the automatic repair (or ammo refill).
    docks holds the times you docked, oldest first.
    """
    i = bisect_left(docks, ts - DOCK_WINDOW)
    return credits < 0 and i < len(docks) and docks[i] <= ts + DOCK_WINDOW


def unrecorded_credits(
    alone: Iterable[CrystalPayment],
    trades: Sequence[tuple[datetime, int]],
    matched: Container[int],
) -> list[int]:
    """The credits the ledger lacks, for each payment that matched no trade.

    The game reports no transaction for a payment in space, or for one that
    arrives while docking. If another trade in the same direction happened at
    that moment, the payment may be part of it, and its credits count as 0.
    """
    times = [ts for ts, _ in trades]
    return [
        0
        if any(i not in matched and trades[i][1] * p.credits > 0 for i in _near(times, p.ts))
        else p.credits
        for p in alone
    ]


# What the ledger sorts credits into, in the order they are shown.
CATEGORIES = ("trade", "ships", "repairs", "missions", "donations", "other")


def category_totals(entries: Iterable[tuple[str, int]]) -> dict[str, int]:
    """The change in credits by category, from (category, change) pairs."""
    totals = dict.fromkeys(CATEGORIES, 0)
    for category, change in entries:
        totals[category] += change
    return totals


def ledger_totals(trades: Iterable[Trade]) -> dict[str, int]:
    """Credits spent and earned on goods, and the profit on sales whose cost is known."""
    spent = earned = other = profit = unknown_cost = 0
    for t in trades:
        if t.kind == "buy":
            spent += -t.credits_change
        elif t.kind == "sell":
            earned += t.credits_change
            if t.unit_cost is not None and t.quantity and t.unit_price is not None:
                profit += (t.unit_price - t.unit_cost) * t.quantity
            else:
                unknown_cost += 1
        else:
            other += t.credits_change
    return {
        "spent_on_buys": spent,
        "earned_from_sales": earned,
        "other_credit_changes": other,
        "net_credits": earned - spent + other,
        "realized_profit": profit,
        "sales_with_unknown_cost": unknown_cost,
    }
