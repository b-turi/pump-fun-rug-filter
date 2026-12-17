"""Pump.fun rug filter: tells your trading bot which new launches to skip, from NoviCheck's on-chain alarms.

It never says "buy". It says which on-chain facts a launch has (many wallets under one control, wallets bundled at
creation, a big dev buy, volume bots, the creator selling and more), and whether any of them is on your skip list.

    from rug_filter import RugFilter
    f = RugFilter()                       # free: one token at a time, about 1 a second
    skip, why = f.should_skip(mint)

    f = RugFilter(key=os.environ["NOVICHECK_KEY"])
    for token, ids, event in f.watch():   # live: every new launch and every new alarm, seconds after it happens
        ...

Data: NoviCheck (https://novicheck.com/api). Free use needs the line "data: NoviCheck (novicheck.com)" where you show it.
Information from the blockchain, not investment advice.
"""
import os
import sys
import time

import requests

API = "https://novicheck.com/api/v1"

# Alarm ids (https://novicheck.com/api#alarms). The default skips the ones that mean the launch is bundled, priced by
# its own money, traded by bots or sold by its creator. Remove or add ids to suit your bot.
DEFAULT_SKIP = {"bundle", "group", "devbuy", "selfprice", "volume", "creator"}
ALL_ALARMS = {"group", "selfprice", "devbuy", "bundle", "volume", "creator", "early",
              "holders", "split", "moved", "top10", "serial", "copycat", "reused", "funder", "tax"}


class RugFilter:
    def __init__(self, key=None, skip=DEFAULT_SKIP, timeout=15):
        self.key = key or os.environ.get("NOVICHECK_KEY")
        self.skip = set(skip)
        self.timeout = timeout
        self.http = requests.Session()
        self.http.headers["User-Agent"] = "pump-fun-rug-filter/1.0"
        if self.key:
            self.http.headers["X-API-Key"] = self.key
        self._last = 0.0
        self.seen = {}          # token -> alarm ids, filled by watch()

    # --- one token ------------------------------------------------------------------------------------------------
    def alarms(self, mint):
        """The token's alarms now: [{"id", "level", "label"}]. Without a key, calls are spaced 1 second apart."""
        for attempt in range(3):
            if not self.key:
                wait = 1.05 - (time.time() - self._last)
                if wait > 0:
                    time.sleep(wait)
                self._last = time.time()
            r = self.http.get(f"{API}/token/{mint}", timeout=self.timeout)
            if r.status_code == 429:
                time.sleep(float(r.headers.get("Retry-After", 2)))
                continue
            r.raise_for_status()
            return r.json().get("flags") or []
        raise RuntimeError("NoviCheck is busy: try again in a minute")

    def should_skip(self, mint):
        """(True, [labels]) when the token has an alarm on your skip list, else (False, [])."""
        hit = [a for a in self.alarms(mint) if a["id"] in self.skip]
        return bool(hit), [a["label"] for a in hit]

    # --- every launch, live (needs a key) -------------------------------------------------------------------------
    def watch(self, every=2.0):
        """Yields (token, alarm ids so far, event) for each new launch and each new alarm. Needs an API key
        (a free 3-day key: https://novicheck.com/api)."""
        if not self.key:
            raise RuntimeError("watch() needs a key: get a free 3-day key at https://novicheck.com/api")
        since = -1                          # start from now
        while True:
            try:
                r = self.http.get(f"{API}/feed", params={"since": since}, timeout=self.timeout)
                if r.status_code == 401:
                    raise RuntimeError("The key is unknown or has ended: https://novicheck.com/api")
                r.raise_for_status()
                page = r.json()
            except requests.RequestException as e:
                print("feed:", e, file=sys.stderr)
                time.sleep(5)
                continue
            for ev in page["events"]:
                ids = self.seen[ev["token"]] = set(ev["all_alarms"])
                yield ev["token"], ids, ev
            since = page["next"]
            if len(self.seen) > 50_000:
                self.seen.clear()
            time.sleep(every)

    def skip_now(self, token):
        """For tokens seen by watch(): True when one of their alarms is on your skip list."""
        return bool(self.seen.get(token, set()) & self.skip)


def main(argv):
    if len(argv) > 1 and argv[1] == "--watch":
        f = RugFilter()
        for token, ids, ev in f.watch():
            name = ev.get("symbol") or token[:6]
            if ids & f.skip:
                print(f"SKIP  {name:12} {token}  {', '.join(a['label'] for a in ev['alarms']) or 'alarms: ' + ', '.join(sorted(ids))}")
            elif ev["type"] == "launch":
                print(f"new   {name:12} {token}  no alarm on your list yet")
        return
    if len(argv) < 2:
        print("usage: python rug_filter.py <pump.fun mint> | --watch   (NOVICHECK_KEY for --watch)")
        return
    skip, why = RugFilter().should_skip(argv[1])
    print("SKIP: " + "; ".join(why) if skip else "No alarm on your skip list (that is not a promise: check the rest yourself).")


if __name__ == "__main__":
    main(sys.argv)
