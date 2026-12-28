# 0018. Record crystals from the game's payment messages

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decided by:** Blair

## Context

Crystals are the game's second currency. Free-to-play players spend them on ships and equipment, and earn them from missions, bots, badges and some sales. [#41](https://github.com/bezurn004/erums-virtual-organizer/issues/41) planned to record crystal prices of trade goods and to skip trades that cost crystals.

The in-game probe ([api-findings](../api-findings.md#summary-of-patterns), pattern 15) showed that no trade good costs crystals, so there is nothing to skip. Some sales pay them, but the game gives no notice before the sale. The only announcement is the chat line `*** 84,997c + 10<gem> added to your account.`

## Decision

The plugin listens to the events for the game's own messages (never player chat), reads that line, and sends a `crystals` message (protocol v3) when it includes crystals, received or spent. Ingest stores one row per payment or purchase in `crystal_changes`. The ledger shows crystals on the trade they came with, matched by the same credits within 10 seconds, and on a line of their own otherwise.

The crystal route filter and crystal prices for trade goods are dropped from #41. Crystal costs of ships and equipment, and naming the source of each reward, are later work.

**Update 2026-12-28 ([#63](https://github.com/bezurn004/erums-virtual-organizer/issues/63), 0.11.0):** the same message now also carries payments of credits alone, with `crystals_change` 0, because the game reports no transaction for credits paid in space. The ledger adds a line of kind `payment` only when no transaction accounts for them.

## Alternatives considered

- **Only compare the balance before and after:** `GetCrystal()` returns the player's crystals (found in the second test round). It cannot say where crystals came from: bots and missions announce theirs only in chat, so the chat line is always needed. The balance is a check on the amounts and the way to see spending.
- **Read `price2` of the goods sold:** it is 0 even for sales that paid crystals.
- **Put the crystals in the `transaction` message:** missions and bots pay crystals without a trade, and it is not known which event comes first.

## Consequences

- Crystals are counted only while the plugin runs, so the ledger shows the crystals received and spent since then, not a balance.
- The line's wording is the game's English text. If it changes, crystals stop being recorded; `text` keeps the original line for checking.
- With enough recorded sales, the data can show when a sale pays crystals.
