# Pump.fun rug filter for trading bots

A small Python module that tells your Pump.fun bot **which new launches to skip**, from on-chain alarms:
many wallets under one control, wallets that bought in the creation block (bundles), a big dev buy, a launch priced by
its own money, volume bots, the creator selling and more. It never says "buy": it only removes launches with the facts you
choose, and your own rules decide the rest.

The alarms come from the [NoviCheck API](https://novicheck.com/api), read from the chain on every Pump.fun launch.

## Quick start

```sh
pip install requests
NOVICHECK_KEY=nc_... python rug_filter.py PASTE_A_PUMP_FUN_MINT        # a free key works
```

From 1 January 2027, 00:00 UTC, every call needs a key. A free one takes 10 seconds: send `/freekey` to
[@novicheckRadarBot](https://t.me/novicheckRadarBot?start=freekey) on Telegram.

```
SKIP: 6 wallets bought at creation; A known volume bot trades it
```

Every new launch, live (needs a paid key; to try it, a **free 3-day key** is on [novicheck.com/api](https://novicheck.com/api), no card, no account):

```sh
NOVICHECK_KEY=nc_... python rug_filter.py --watch
```

```
new   DOGEAI       7xKX...pump  no alarm on your list yet
SKIP  RUGME        9wQd...pump  4 wallets bought at creation
SKIP  MOON         3eRt...pump  The creator's wallet has sold
```

## In your bot

```python
from rug_filter import RugFilter

f = RugFilter()                                   # free: one token at a time, about 1 a second
skip, why = f.should_skip(mint)                   # (True, ["6 wallets bought at creation", ...])
if skip:
    return                                        # leave this launch alone

f = RugFilter(key=os.environ["NOVICHECK_KEY"])    # live: every launch and every new alarm
for token, alarm_ids, event in f.watch():
    if event["type"] == "launch" and not (alarm_ids & f.skip):
        your_own_rules(token, event)
```

[example_bot.py](example_bot.py) shows the whole loop. It only prints; it never trades.

## Choose what to skip

`RugFilter(skip={...})` takes alarm ids. The default is `bundle`, `group`, `devbuy`, `selfprice`, `volume` and `creator`.

| id | What it means |
|---|---|
| `bundle` | 3 or more wallets bought in the block the token was created |
| `group` | Wallets under one control (they signed transactions together) bought a big share |
| `devbuy` | The creator bought half the supply or more at launch |
| `selfprice` | Its pool was filled in the launch second: that money, not trading, made its market cap |
| `volume` | A known volume bot, Pump.fun's Mayhem agent, or one looping wallet trades it |
| `creator` | The creator's wallet has sold |
| `early` | Half or more of the first-30-second buys were sold |

The token card also has `holders`, `split`, `moved`, `top10`, `serial`, `copycat`, `reused`, `funder` and `tax`
([what each means](https://novicheck.com/api#alarms)). How each is computed: [novicheck.com/methodology](https://novicheck.com/methodology).

## Timing

The live feed sends a new launch 2 to 3 seconds after it is created, then each alarm as it turns on. That suits bots
that act in a launch's first minutes; it is too late for bots that buy in the creation block itself.

## Limits

| | Token checks | Live feed |
|---|---|---|
| Free key | 100 a day, up to 1 a second | 10 minutes late (`/feed/demo`) |
| Free trial (3 days) | 1 a second | live |
| API ($39 / 30 days, or $399 a year) | up to 2 a second | live |
| Business ($199 / 30 days, or $1,999 a year) | up to 5 a second | live, and you may pass the data on |

## Also

- MCP server for AI agents (Claude, Cursor, VS Code): `https://novicheck.com/mcp`
- Full API reference: [novicheck.com/api.md](https://novicheck.com/api.md), [OpenAPI](https://novicheck.com/openapi.json)
- More examples: [b-turi/novicheck-api](https://github.com/b-turi/novicheck-api)

No alarm does not mean safe: it means none of these facts was seen on the chain. Information from the blockchain,
not investment advice. Free use of the data needs the line "data: NoviCheck (novicheck.com)" where you show it.

MIT licensed.
