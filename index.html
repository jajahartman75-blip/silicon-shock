#!/usr/bin/env python3
"""Fetch live supply chain signals for Silicon Shock and write data/live.json.

Sources
  - GDELT DOC 2.0 API (no key): news volume and headlines per risk topic
  - Google News RSS search (no key): fallback headline counts when GDELT refuses
  - FRED (FRED_API_KEY): Producer Price Index, industrial gas manufacturing
  - FRED daily series of EIA data: Henry Hub natural gas spot, Brent crude spot
    (EIA API v2 with EIA_API_KEY is a backup)

Every source fails on its own. When a call fails, the previous value in
data/live.json is kept and the error is recorded, so one outage never
blanks the site. Standard library only: no pip install needed.
"""
import datetime as dt
import json
import os
import sys
import time
import email.utils
import xml.etree.ElementTree as ET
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
        "gnews": '"Taiwan Strait" (drills OR blockade OR quarantine OR "live-fire" OR "coast guard")',
    },
    {
        "key": "shipping_lanes",
        "label": "South China Sea and Malacca shipping",
        "query": '("South China Sea" OR "Strait of Malacca" OR "Bashi Channel") (shipping OR vessel OR collision OR blockade OR standoff) sourcelang:english',
        "gnews": '("South China Sea" OR "Strait of Malacca") (shipping OR vessel OR collision OR blockade OR standoff)',
    },
    {
        "key": "hormuz_lng",
        "label": "Hormuz and LNG supply",
        "query": '("Strait of Hormuz" OR "Ras Laffan" OR "liquefied natural gas") (closure OR attack OR disruption OR tanker OR shipping) sourcelang:english',
        "gnews": '"Strait of Hormuz" (tanker OR LNG OR shipping) (attack OR attacked OR fire OR seized OR closure OR blocked)',
    },
    {
        "key": "us_export",
        "label": "U.S. chip export controls",
        "query": '("export controls" OR "export ban" OR "Entity List") (chips OR semiconductor OR semiconductors OR Nvidia) China sourcelang:english',
        "gnews": '("export controls" OR "chip ban" OR "Export Controls Modernization Act") (chips OR semiconductor OR Nvidia) China',
    },
    {
        "key": "china_minerals",
        "label": "China minerals export curbs",
        "query": '(gallium OR germanium OR "rare earth" OR "rare earths" OR antimony) ("export controls" OR "export control" OR "export ban" OR license OR licence) China sourcelang:english',
        "gnews": '(gallium OR germanium OR "rare earth" OR "rare earths" OR antimony) China ("export controls" OR "export ban" OR "export curbs")',
    },
    {
        "key": "helium",
        "label": "Helium supply",
        "query": 'helium (shortage OR supply OR price OR allocation) (semiconductor OR chips OR chipmakers OR Qatar) sourcelang:english',
        "gnews": 'helium (shortage OR "supply chain" OR prices) (semiconductor OR chipmakers OR fabs)',
    },
    {
        "key": "taiwan_quake",
        "label": "Taiwan earthquakes and power",
        "query": '("Taiwan earthquake" OR "Taiwan blackout" OR "Taiwan power outage" OR Taipower) (TSMC OR fab OR chip OR outage OR rationing) sourcelang:english',
        "gnews": '("Taiwan earthquake" OR "Taiwan power outage" OR Taipower) (TSMC OR chip OR fab)',
    },
]

# Dated deadlines shown as countdowns on the site (from cited sources).
DEADLINES = [
    {
        "date": "2027-01-01",
        "label": "U.S. Export Controls Modernization Act takes effect, without the President's signature",
        "after": "IN FORCE",
        "source": "Yahoo News, Dec 30, 2026",
        "url": "https://www.yahoo.com/news/politics/articles/bill-barring-advanced-ai-chip-214000690.html",
    },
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

# Open threats with no fixed date, shown under the deadlines.
WATCH = [
    {
        "status": "THREAT",
        "label": "China weighs retaliation for the U.S. chip law",
        "detail": "Reported options include wider rare earth curbs up to a ban and limits on foreign-made chip tools that contain Chinese rare earths",
        "source": "Seoul Economic Daily, Dec 30, 2026",
        "url": "https://en.sedaily.com/world/2026/12/30/china-weighs-rare-earths-robots-law-to-counter-us-chip-act",
    },
]

# Analyst floors: news volume compares this week with the 4 weeks before, so a crisis
# that has been in the news for a month can score Low. While a floor is active, the
# topic cannot score below it. Each floor needs a reason, a source and an end date.
FLOORS = {
    "us_export": {
        "level": 2, "until": "2027-03-31",
        "reason": "The Export Controls Modernization Act takes effect Jan 1, 2027 and China has vowed countermeasures",
        "url": "https://www.yahoo.com/news/politics/articles/bill-barring-advanced-ai-chip-214000690.html",
    },
    "china_minerals": {
        "level": 2, "until": "2027-02-28",
        "reason": "China is weighing wider rare earth curbs in retaliation, and its current suspensions end Jan 10 and Jan 27, 2027",
        "url": "https://en.sedaily.com/world/2026/12/30/china-weighs-rare-earths-robots-law-to-counter-us-chip-act",
    },
    "taiwan_strait": {
        "level": 1, "until": "2027-01-31",
        "reason": "China Coast Guard ships entered Kinmen's restricted waters four times in December 2026",
        "url": "https://news.vocofm.com/en/%E4%B8%AD%E5%9C%8B%E6%96%B0%E8%81%9E/227581/",
    },
}


def apply_floors(topics):
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    for key, t in topics.items():
        base = t.get("computedLevel", t.get("level"))
        if not isinstance(base, int):
            continue
        f = FLOORS.get(key)
        if f and today <= f["until"] and base < f["level"]:
            t["level"] = f["level"]
            t["floor"] = {"level": f["level"], "reason": f["reason"], "url": f["url"], "until": f["until"]}
        else:
            t["level"] = base
            t.pop("floor", None)
        t["computedLevel"] = base
        t["levelName"] = LEVELS[t["level"]]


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


def get_text(url, timeout=25):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; silicon-shock-live-data/1.0)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} {e.reason}") from None


def gnews_window(query, start, end):
    """Headlines Google News lists for one date window (it returns at most 100)."""
    q = f"{query} after:{start.isoformat()} before:{end.isoformat()}"
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"})
    root = ET.fromstring(get_text(url))
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        src = it.find("source")
        source = (src.text or "").strip() if src is not None and src.text else ""
        if source and title.endswith(" - " + source):
            title = title[: -len(" - " + source)].strip()
        try:
            when = email.utils.parsedate_to_datetime(it.findtext("pubDate") or "")
            when = when.astimezone(dt.timezone.utc)
        except Exception:  # noqa: BLE001
            continue
        items.append({"title": title, "url": (it.findtext("link") or "").strip(),
                      "domain": source, "when": when})
    return items


def fetch_topic_gnews(t):
    """Fallback when GDELT refuses: count Google News headlines in the last 7 days
    and in each of the 4 weeks before, then score them the same way."""
    today = dt.datetime.now(dt.timezone.utc).date()
    seen = set()
    weeks = []      # weeks[0] = last 7 days, weeks[1..4] = the 4 weeks before
    capped = False
    daily = {}
    recent = []
    for w in range(5):
        end = today + dt.timedelta(days=1) - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=7)
        items = gnews_window(t["gnews"], start, end)
        capped = capped or len(items) >= 100
        n = 0
        for a in items:
            k = a["title"].lower()
            if not a["title"] or k in seen:
                continue
            seen.add(k)
            n += 1
            d = a["when"].date().isoformat()
            daily[d] = daily.get(d, 0) + 1
            if w == 0:
                recent.append(a)
        weeks.append(n)
        time.sleep(4)
    last7 = weeks[0]
    baseline = sum(weeks[1:]) / 4.0
    lvl, ratio = level_from_news(last7, baseline)
    recent.sort(key=lambda a: a["when"], reverse=True)
    arts = [{"title": a["title"], "url": a["url"], "domain": a["domain"],
             "date": a["when"].strftime("%Y-%m-%dT%H:%M:%SZ")} for a in recent[:5]]
    start_day = today - dt.timedelta(days=34)
    days = [(start_day + dt.timedelta(days=i)).isoformat() for i in range(35)]
    return {
        "label": t["label"], "method": "news_volume", "source": "Google News (fallback)",
        "level": lvl, "levelName": LEVELS[lvl],
        "last7": last7, "baseline7": round(baseline, 1), "ratio": round(ratio, 2),
        "capped": capped,
        "daily": [{"date": d, "count": daily.get(d, 0)} for d in days],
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

    gdelt_blocked = False
    for t in TOPICS:
        result, why = None, ""
        if gdelt_blocked:
            why = "GDELT refused earlier this run"
        elif time.time() - started > budget:
            why = "GDELT time budget used up"
        else:
            try:
                result = fetch_topic(t)
                result["source"] = "GDELT"
            except Exception as e:  # noqa: BLE001
                why = f"GDELT: {e}"
                if "429" in str(e):
                    gdelt_blocked = True  # GitHub's shared servers are rate limited; stop asking this run
                time.sleep(5)
        if result is None:
            log(f"note  topic {t['key']}: {why[:120]} -> trying Google News")
            try:
                result = fetch_topic_gnews(t)
            except Exception as e:  # noqa: BLE001
                why = f"{why}; Google News: {e}"
        if result is not None:
            result["computedLevel"] = result["level"]
            data["topics"][t["key"]] = result
            log(f"ok    topic {t['key']}: {result['levelName']} ({result['source']}, "
                f"{result['last7']} articles vs {result['baseline7']}/week)")
        else:
            prev = data["topics"].get(t["key"], {"label": t["label"]})
            prev["status"] = "error"
            prev["error"] = why[:300]
            data["topics"][t["key"]] = prev
            errors.append(f"topic {t['key']}: {why}")
            log(f"error topic {t['key']}: {why[:300]}")

    apply_floors(data["topics"])
    data["deadlines"] = DEADLINES
    data["watch"] = WATCH
    data["mode"] = "live"
    data["updated"] = now_iso()
    data["errors"] = errors
    data["method"] = ("Topic levels compare the last 7 days of matching news articles (GDELT, or Google News "
                      "headlines when GDELT is unavailable) with the "
                      "average week of the 4 weeks before. Price levels compare the latest value with its "
                      "90-day average (energy) or 12 months earlier (industrial gas). Where a threat is "
                      "already in force, an analyst floor keeps its topic from scoring below a set level until a "
                      "stated end date, so a month-long crisis does not read as normal.")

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
