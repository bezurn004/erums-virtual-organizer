# Assisted trading, Phase A2: confirmed buy and sell

- **Epic:** [Assisted trading](README.md)
- **Status:** Planned

- [ ] Probe: `PurchaseMerchandiseItem(itemid, amount, callback)` and `SellInventoryItem(itemid, amount)` behaviour, callback results, and how they show in `TRANSACTION_COMPLETED`.
- [ ] Docked at the chosen route's buy station, the plugin offers "Buy N <item> at P (total)? `/vtrade go`". At the sell station it offers the sale the same way.
- [ ] Safety checks before each trade: live price within the plan's limit, credits, cargo space, `IsTransactionInProgress()`, spending cap.
- [ ] The ledger records these trades like any other.

**Exit check:** a full buy-fly-sell loop is done with two confirmations, and a price change past the limit stops the trade with a clear message.
