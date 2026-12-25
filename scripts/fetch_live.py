#!/usr/bin/env python3
"""Fetch live supply chain signals for Silicon Shock and write data/live.json.

Sources
  - GDELT DOC 2.0 API (no key): news volume and headlines per risk topic
  - FRED (FRED_API_KEY): Producer Price Index, industrial gas manufacturing
  - EIA API v2 (EIA_API_KEY): Henry Hub natural gas spot, Brent crude spot

Every source fails on its own. When a call fails, the previous value in
data/live.json is kept and the error is recorded, so one outage never
blanks the site. Standard library only: no pip install needed.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "live.json")
UA = {"User-Agent": "silicon-shock-live-data/1.0 (educational supply chain case study)"}

LEVELS = ["Low", "Watch", "Elevated", "High"]

# Risk topics scored from news volume. Queries use GDELT DOC 2.0 syntax:
# quoted phrases, OR groups in parentheses, sourcelang filter.
TOPICS = [
    {
        "key": "taiwan_strait",
        "label": "Taiwan Strait military activity",
        "query": '("Taiwan Strait" OR "around Taiwan") (drills OR blockade OR quarantine OR "live-fire" OR "coast guard") sourcelang:english',
    },
    {
        "key": "shipping_lanes",
        "label": "South China Sea and Malacca shipping",
        "query": '("South China Sea" OR "Strait of Malacca" OR "Bashi Channel") (shipping OR vessel OR collision OR blockade OR standoff) sourcelang:english',
    },
    {
        "key": "hormuz_lng",
        "label": "Hormuz and LNG supply",
        "query": '("Strait of Hormuz" OR "Ras Laffan" OR "liquefied natural gas") (closure OR attack OR disruption OR tanker OR shipping) sourcelang:english',
    },
    {
        "key": "us_export",
        "label": "U.S. chip export controls",
        "query": '("export controls" OR "export ban" OR "Entity List") (chips OR semiconductor OR semiconductors OR Nvidia) China sourcelang:english',
    },
    {
        "key": "china_minerals",
        "label": "China minerals export curbs",
        "query": '(gallium OR germanium OR "rare earth" OR "rare earths" OR antimony) ("export controls" OR "export control" OR "export ban" OR license OR licence) China sourcelang:english',
    },
    {
        "key": "helium",
        "label": "Helium supply",
        "query": 'helium (shortage OR supply OR price OR allocation) (semiconductor OR chips OR chipmakers OR Qatar) sourcelang:english',
    },
    {
        "key": "taiwan_quake",
        "label": "Taiwan earthquakes and power",
        "query": '("Taiwan earthquake" OR "Taiwan blackout" OR "Taiwan power outage" OR Taipower) (TSMC OR fab OR chip OR outage OR rationing) sourcelang:english',
    },
]

# Dated deadlines shown as countdowns on the site (from cited sources).
DEADLINES = [
    {
        "date": "2027-01-10",
        "label": "China's suspension of its expanded rare earth export controls ends",
        "source": "Batong, China Export Controls 2026",
        "url": "https://www.batongls.com/news/china-dual-use-export-controls-rare-earths.html",
    },
    {
        "date": "2027-01-27",
        "label": "China's suspension of its ban on U.S.-bound gallium, germanium and antimony ends",
        "source": "Batong, China Export Controls 2026",
        "url": "https://www.batongls.com/news/china-dual-use-export-controls-rare-earths.html",
    },
]


def log(msg):
    print(msg, flush=True)


def get_json(url, tries=2, wait=5, timeout=25):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8", "replace")
            try:
                return json.loads(body)
            except json.JSONDecodeError:
                # GDELT answers errors (bad query, rate limit) as plain text
                raise RuntimeError("Non-JSON response: " + body[:200].strip())
        except urllib.error.HTTPError as e:
            # Keep the site's own explanation (FRED and EIA say why a key was refused)
            try:
                detail = e.read().decode("utf-8", "replace")[:240]
            except Exception:  # noqa: BLE001
                detail = ""
            detail = " ".join(detail.split())
            # never let a key end up in the public live.json
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            for k in q.get("api_key", []):
                if k:
                    detail = detail.replace(k, "***")
            last = RuntimeError(f"HTTP {e.code} {e.reason}" + (f" - {detail}" if detail else ""))
            if e.code in (400, 401, 403, 404):
                break  # a bad key or request will not fix itself on a retry
            if e.code == 429 and i < tries - 1:
                time.sleep(30)  # GDELT rate limit: back off longer
                continue
            if i < tries - 1:
                time.sleep(wait * (i + 1))
        except Exception as e:  # noqa: BLE001 - log and retry any other failure
            last = e
            if i < tries - 1:
                time.sleep(wait * (i + 1))
    raise RuntimeError(str(last))


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def gdelt_date(s):
    # 20261224T120000Z -> 2026-12-24T12:00:00Z
    try:
        return dt.datetime.strptime(s, "%Y%m%dT%H%M%SZ").strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:  # noqa: BLE001
        return s


def level_from_news(last7, baseline):
    ratio = last7 / max(baseline, 1.0)
    if last7 < 5:
        lvl = 0
    elif ratio >= 2.5:
        lvl = 3
    elif ratio >= 1.6:
        lvl = 2
    elif ratio >= 1.15:
        lvl = 1
    else:
        lvl = 0
    return lvl, ratio


def fetch_topic(t):
    base = "https://api.gdeltproject.org/api/v2/doc/doc?"
    q = {"query": t["query"], "mode": "timelinevolraw", "format": "json", "timespan": "35d"}
    tl = get_json(base + urllib.parse.urlencode(q))
    daily = {}
    for series in tl.get("timeline", []):
        for p in series.get("data", []):
            day = str(p.get("date", ""))[:8]
            if day:
                daily[day] = daily.get(day, 0) + int(p.get("value") or 0)
    days = sorted(daily)
    counts = [daily[d] for d in days]
    last7 = sum(counts[-7:])
    prior = counts[:-7][-28:]
    baseline = (sum(prior) / len(prior) * 7) if prior else 0.0
    lvl, ratio = level_from_news(last7, baseline)
    time.sleep(10)  # GDELT asks for at most one request every 5 seconds

    q = {"query": t["query"], "mode": "artlist", "format": "json", "timespan": "7d",
         "maxrecords": "8", "sort": "hybridrel"}
    al = get_json(base + urllib.parse.urlencode(q))
    arts = []
    seen = set()
    for a in al.get("articles", []):
        title = (a.get("title") or "").strip()
        if not title or title.lower() in seen:
            continue
        seen.add(title.lower())
        arts.append({"title": title, "url": a.get("url"), "domain": a.get("domain"),
                     "date": gdelt_date(a.get("seendate", ""))})
        if len(arts) == 5:
            break
    time.sleep(10)
    return {
        "label": t["label"], "method": "news_volume", "level": lvl, "levelName": LEVELS[lvl],
        "last7": last7, "baseline7": round(baseline, 1), "ratio": round(ratio, 2),
        "daily": [{"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "count": daily[d]} for d in days],
        "articles": arts, "status": "ok", "fetched": now_iso(),
    }


def pct(a, b):
    return (a - b) / b * 100.0 if b else 0.0


def level_from_pct(p, steps):
    lvl = 0
    for i, s in enumerate(steps, start=1):
        if p >= s:
            lvl = i
    return lvl


def fetch_fred(series_id, label, unit, note):
    key = (os.environ.get("FRED_API_KEY") or "").strip().strip("\"'")
    if not key:
        raise RuntimeError("FRED_API_KEY is not set")
    url = "https://api.stlouisfed.org/fred/series/observations?" + urllib.parse.urlencode({
        "series_id": series_id, "api_key": key, "file_type": "json",
        "sort_order": "desc", "limit": "40"})
    j = get_json(url)
    obs = [(o["date"], float(o["value"])) for o in j.get("observations", []) if o.get("value") not in (None, ".", "")]
    if not obs:
        raise RuntimeError("no observations")
    obs.sort()
    latest = obs[-1]
    yoy_ref = obs[-13] if len(obs) >= 13 else obs[0]
    change = pct(latest[1], yoy_ref[1])
    lvl = level_from_pct(change, [5, 10, 20])
    return {
        "label": label, "unit": unit, "source": "FRED (U.S. Bureau of Labor Statistics)",
        "url": f"https://fred.stlouisfed.org/series/{series_id}", "note": note,
        "latest": {"date": latest[0], "value": latest[1]},
        "change": round(change, 1), "changeLabel": f"vs {yoy_ref[0][:7]}",
        "level": lvl, "levelName": LEVELS[lvl],
        "history": [{"date": d, "value": v} for d, v in obs[-24:]],
        "status": "ok", "fetched": now_iso(),
    }


def fetch_eia(route, series, label, unit, note, src_url):
    key = (os.environ.get("EIA_API_KEY") or "").strip().strip("\"'")
    if not key:
        raise RuntimeError("EIA_API_KEY is not set")
    params = [("api_key", key), ("frequency", "daily"), ("data[0]", "value"),
              ("facets[series][]", series), ("sort[0][column]", "period"),
              ("sort[0][direction]", "desc"), ("length", "140")]
    url = f"https://api.eia.gov/v2/{route}/data/?" + urllib.parse.urlencode(params)
    j = get_json(url)
    rows = []
    for r in j.get("response", {}).get("data", []):
        try:
            rows.append((r["period"], float(r["value"])))
        except (KeyError, TypeError, ValueError):
            continue
    if not rows:
        raise RuntimeError("no data rows")
    rows.sort()
    latest = rows[-1]
    window = [v for _, v in rows[-91:-1]] or [latest[1]]
    avg = sum(window) / len(window)
    change = pct(latest[1], avg)
    lvl = level_from_pct(change, [10, 20, 40])
    return {
        "label": label, "unit": unit, "source": "U.S. Energy Information Administration",
        "url": src_url, "note": note,
        "latest": {"date": latest[0], "value": latest[1]},
        "change": round(change, 1), "changeLabel": "vs 90-day average",
        "level": lvl, "levelName": LEVELS[lvl],
        "history": [{"date": d, "value": v} for d, v in rows[-120:]],
        "status": "ok", "fetched": now_iso(),
    }


def fetch_fred_daily(series_id, label, unit, note):
    """Daily FRED price series (EIA data republished by FRED): latest vs 90-day average."""
    key = (os.environ.get("FRED_API_KEY") or "").strip().strip("\"'")
    if not key:
        raise RuntimeError("FRED_API_KEY is not set")
    url = "https://api.stlouisfed.org/fred/series/observations?" + urllib.parse.urlencode({
        "series_id": series_id, "api_key": key, "file_type": "json",
        "sort_order": "desc", "limit": "160"})
    j = get_json(url)
    rows = [(o["date"], float(o["value"])) for o in j.get("observations", []) if o.get("value") not in (None, ".", "")]
    if not rows:
        raise RuntimeError("no observations")
    rows.sort()
    latest = rows[-1]
    window = [v for _, v in rows[-91:-1]] or [latest[1]]
    avg = sum(window) / len(window)
    change = pct(latest[1], avg)
    lvl = level_from_pct(change, [10, 20, 40])
    return {
        "label": label, "unit": unit, "source": "FRED (U.S. Energy Information Administration data)",
        "url": f"https://fred.stlouisfed.org/series/{series_id}", "note": note,
        "latest": {"date": latest[0], "value": latest[1]},
        "change": round(change, 1), "changeLabel": "vs 90-day average",
        "level": lvl, "levelName": LEVELS[lvl],
        "history": [{"date": d, "value": v} for d, v in rows[-120:]],
        "status": "ok", "fetched": now_iso(),
    }


def eia_or_fred(fred_id, eia_args, label, unit, note):
    """EIA blocks some cloud servers (GitHub Actions), so FRED's copy of the
    same EIA series comes first; the EIA API is a fallback if an EIA key is set."""
    try:
        return fetch_fred_daily(fred_id, label, unit, note)
    except Exception as first:  # noqa: BLE001
        if not (os.environ.get("EIA_API_KEY") or "").strip():
            raise
        try:
            return fetch_eia(eia_args[0], eia_args[1], label, unit, note, eia_args[2])
        except Exception:  # noqa: BLE001
            raise first


SERIES = [
    ("industrial_gas", lambda: fetch_fred(
        "PCU325120325120", "Industrial gas prices (helium proxy)", "index",
        "Helium has no public spot price. This U.S. producer price index for industrial gas makers is the closest public signal.")),
    ("henry_hub", lambda: eia_or_fred(
        "DHHNGSP", ("natural-gas/pri/fut", "RNGWHHD", "https://www.eia.gov/dnav/ng/hist/rngwhhdd.htm"),
        "Natural gas, Henry Hub spot", "$/MMBtu",
        "U.S. benchmark. Asian LNG prices that Taiwan pays are not free to publish, but tend to move with global gas markets.")),
    ("brent", lambda: eia_or_fred(
        "DCOILBRENTEU", ("petroleum/pri/spt", "RBRTE", "https://www.eia.gov/dnav/pet/hist/rbrted.htm"),
        "Brent crude oil spot", "$/bbl",
        "Drives jet fuel and air freight costs on every J&J lane.")),
]


def main():
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:  # noqa: BLE001
        data = {}
    data.setdefault("topics", {})
    data.setdefault("series", {})
    errors = []
    started = time.time()
    budget = 7 * 60  # stop asking GDELT after 7 minutes so the run never times out

    # prices first: they are quick and do not depend on GDELT being responsive
    for key, fn in SERIES:
        try:
            data["series"][key] = fn()
            log(f"ok    series {key}: {data['series'][key]['latest']}")
        except Exception as e:  # noqa: BLE001
            prev = data["series"].get(key, {})
            prev["status"] = "error"
            prev["error"] = str(e)[:300]
            data["series"][key] = prev
            errors.append(f"series {key}: {e}")
            log(f"error series {key}: {e}")

    for t in TOPICS:
        if time.time() - started > budget:
            prev = data["topics"].get(t["key"], {"label": t["label"]})
            prev["status"] = "error"
            prev["error"] = "skipped: GDELT time budget used up this run"
            data["topics"][t["key"]] = prev
            errors.append(f"topic {t['key']}: skipped (time budget)")
            log(f"skip  topic {t['key']}: time budget used up")
            continue
        try:
            data["topics"][t["key"]] = fetch_topic(t)
            log(f"ok    topic {t['key']}: {data['topics'][t['key']]['levelName']}")
        except Exception as e:  # noqa: BLE001
            prev = data["topics"].get(t["key"], {"label": t["label"]})
            prev["status"] = "error"
            prev["error"] = str(e)[:300]
            data["topics"][t["key"]] = prev
            errors.append(f"topic {t['key']}: {e}")
            log(f"error topic {t['key']}: {e}")
            time.sleep(10)

    data["deadlines"] = DEADLINES
    data["mode"] = "live"
    data["updated"] = now_iso()
    data["errors"] = errors
    data["method"] = ("Topic levels compare the last 7 days of matching news articles (GDELT) with the "
                      "average week of the 4 weeks before. Price levels compare the latest value with its "
                      "90-day average (energy) or 12 months earlier (industrial gas).")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    log(f"wrote {OUT} with {len(errors)} error(s)")
    ok_topics = sum(1 for t in data["topics"].values() if t.get("status") == "ok")
    if ok_topics == 0 and all(s.get("status") != "ok" for s in data["series"].values()):
        sys.exit(1)  # nothing worked: fail the run so it shows red in Actions


if __name__ == "__main__":
    main()
