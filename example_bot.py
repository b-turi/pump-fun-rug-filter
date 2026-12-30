"""Where the filter goes in a trading bot: before the bot acts on a new launch. This example only prints; it never trades.

    LIVE=1 NOVICHECK_KEY=... python example_bot.py     # a paid key or the trial, live: every new launch, skipped or passed to your own rules
"""
import os

from rug_filter import RugFilter

f = RugFilter(key=os.environ.get("NOVICHECK_KEY"), skip={"bundle", "group", "devbuy", "selfprice", "volume", "creator"})


def your_own_rules(token, event):
    """Your bot's logic goes here (liquidity, price, your limits). The filter only removes launches with alarms."""
    print("to your rules:", event.get("symbol") or token[:6], token)


if os.environ.get("LIVE"):
    for token, ids, event in f.watch():
        if event["type"] != "launch":
            continue                      # a later alarm on a token you already saw: f.skip_now(token) is now True
        if ids & f.skip:
            print("skip:", event.get("symbol") or token[:6], sorted(ids & f.skip))
        else:
            your_own_rules(token, event)
else:
    # without the live feed: check the tokens your bot finds itself, one a second
    for token in ["PASTE_A_PUMP_FUN_MINT"]:
        skip, why = f.should_skip(token)
        print("skip:" if skip else "to your rules:", token, why)
