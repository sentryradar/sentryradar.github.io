"""Fetch market index daily OHLC data and upcoming AI conferences for SentryRadar."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
INDICES_PATH = DATA_DIR / "indices.json"
CONFERENCES_PATH = DATA_DIR / "conferences.json"

INDEX_SPECS: list[dict[str, str]] = [
    {"key": "US", "country": "미국", "name": "S&P 500", "symbol": "^GSPC"},
    {"key": "KR", "country": "한국", "name": "KOSPI", "symbol": "^KS11"},
    {"key": "JP", "country": "일본", "name": "Nikkei 225", "symbol": "^N225"},
    {"key": "CN", "country": "중국", "name": "상하이종합", "symbol": "000001.SS"},
]

TOP_CONFERENCE_SLUGS: tuple[str, ...] = (
    "neurips",
    "icml",
    "iclr",
    "cvpr",
    "iccv",
    "eccv",
    "acl",
    "emnlp",
    "naacl",
    "aaai",
    "kdd",
    "siggraph",
    "www",
)

FIELD_MAP: dict[str, str] = {
    "computer-vision": "CV",
    "computer-graphics": "CV",
    "natural-language-processing": "NLP",
    "machine-learning": "ML",
    "representation-learning": "ML",
    "reinforcement-learning": "ML",
    "data-mining": "AI",
    "robotics": "AI",
}


def fetch_text(url: str, timeout: int = 15) -> str:
    """Fetch UTF-8 text from an HTTP endpoint."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; SentryRadarBot/1.0)",
            "Accept": "application/json, text/plain, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def load_existing_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    """Load an existing JSON file or return a fallback dictionary."""
    if not path.exists():
        return default
    try:
        loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return loaded
    except (OSError, json.JSONDecodeError):
        return default


def fetch_index_bars(spec: dict[str, str], bar_limit: int = 30) -> dict[str, Any]:
    """Fetch recent daily OHLC bars for one index from Yahoo Finance Chart API."""
    encoded = urllib.parse.quote(spec["symbol"], safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range=3mo&interval=1d"
    payload: dict[str, Any] = json.loads(fetch_text(url))
    result = payload["chart"]["result"][0]
    meta: dict[str, Any] = result.get("meta", {})
    gmt_offset = int(meta.get("gmtoffset", 0))
    tz = timezone(timedelta(seconds=gmt_offset))

    timestamps: list[int] = result.get("timestamp", [])
    quote: dict[str, list[float | None]] = result["indicators"]["quote"][0]
    opens = quote.get("open", [])
    highs = quote.get("high", [])
    lows = quote.get("low", [])
    closes = quote.get("close", [])

    dedup_bars: dict[str, dict[str, Any]] = {}
    for ts, o_val, h_val, l_val, c_val in zip(timestamps, opens, highs, lows, closes):
        if None in (o_val, h_val, l_val, c_val):
            continue
        dt_str = datetime.fromtimestamp(int(ts), tz=tz).strftime("%Y-%m-%d")
        dedup_bars[dt_str] = {
            "time": dt_str,
            "open": round(float(o_val), 2),
            "high": round(float(h_val), 2),
            "low": round(float(l_val), 2),
            "close": round(float(c_val), 2),
        }

    bars = [dedup_bars[k] for k in sorted(dedup_bars.keys())][-bar_limit:]
    if len(bars) < 2:
        raise ValueError(f"Insufficient bars for {spec['symbol']}")

    last_bar = bars[-1]
    prev_bar = bars[-2]
    change = round(last_bar["close"] - prev_bar["close"], 2)
    change_pct = round((change / prev_bar["close"]) * 100.0, 2) if prev_bar["close"] else 0.0

    return {
        "key": spec["key"],
        "country": spec["country"],
        "name": spec["name"],
        "symbol": spec["symbol"],
        "last_date": last_bar["time"],
        "last_close": last_bar["close"],
        "prev_close": prev_bar["close"],
        "change": change,
        "change_pct": change_pct,
        "high_30d": max(bar["high"] for bar in bars),
        "low_30d": min(bar["low"] for bar in bars),
        "bars": bars,
    }


def strip_quotes(value: str) -> str:
    """Trim whitespace and matching single/double quotes from a YAML scalar."""
    cleaned = value.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ("'", '"'):
        return cleaned[1:-1].strip()
    return cleaned


def parse_conference_yaml(raw_yaml: str) -> list[dict[str, Any]]:
    """Parse conference blocks from an ai-deadlines YAML file using stdlib only."""
    blocks = re.split(r"(?m)^-\s+(?=title:\s)", raw_yaml.strip())
    parsed: list[dict[str, Any]] = []

    for block in blocks:
        block = block.strip()
        if not block.startswith("title:") and not block.startswith("- title:"):
            continue
        lines = block.splitlines()
        entry: dict[str, Any] = {"tags": [], "deadlines": []}
        in_tags = False
        in_deadlines = False
        current_deadline: dict[str, str] | None = None

        for idx, line in enumerate(lines):
            normalized = line[2:] if idx == 0 and line.startswith("- ") else line
            stripped = normalized.strip()
            if not stripped or stripped.startswith("#"):
                continue

            indent = len(normalized) - len(normalized.lstrip(" "))
            if indent <= 2 and not stripped.startswith("- "):
                in_tags = False
                in_deadlines = False
                current_deadline = None
                if ":" in stripped:
                    k, v = stripped.split(":", 1)
                    k = k.strip()
                    v = v.strip()
                    if k == "tags":
                        in_tags = True
                    elif k == "deadlines":
                        in_deadlines = True
                    else:
                        entry[k] = strip_quotes(v)
                continue

            if in_tags and stripped.startswith("- "):
                entry["tags"].append(strip_quotes(stripped[2:]))
                continue

            if in_deadlines:
                if stripped.startswith("- "):
                    current_deadline = {}
                    entry["deadlines"].append(current_deadline)
                    rest = stripped[2:].strip()
                    if ":" in rest:
                        dk, dv = rest.split(":", 1)
                        current_deadline[dk.strip()] = strip_quotes(dv)
                elif current_deadline is not None and ":" in stripped:
                    dk, dv = stripped.split(":", 1)
                    current_deadline[dk.strip()] = strip_quotes(dv)

        if "title" in entry and "year" in entry:
            parsed.append(entry)

    return parsed


def classify_field(tags: list[str], title: str) -> str:
    """Map conference tags or acronym to a concise display field."""
    for tag in tags:
        if tag in FIELD_MAP:
            return FIELD_MAP[tag]
    upper = title.upper()
    if upper in {"CVPR", "ICCV", "ECCV", "SIGGRAPH"}:
        return "CV"
    if upper in {"ACL", "EMNLP", "NAACL"}:
        return "NLP"
    if upper in {"NEURIPS", "ICML", "ICLR"}:
        return "ML"
    return "AI"


def extract_next_deadline(entry: dict[str, Any], today_str: str) -> tuple[str, str]:
    """Return the nearest upcoming deadline label and ISO date if available."""
    candidates: list[tuple[str, str]] = []
    for item in entry.get("deadlines", []):
        raw_date = str(item.get("date", ""))[:10]
        if re.match(r"^\d{4}-\d{2}-\d{2}$", raw_date):
            label = str(item.get("label") or item.get("type") or "마감")
            candidates.append((raw_date, label))
    if not candidates and isinstance(entry.get("deadline"), str):
        raw_dl = entry["deadline"][:10]
        if re.match(r"^\d{4}-\d{2}-\d{2}$", raw_dl):
            candidates.append((raw_dl, "Paper submission"))

    upcoming = [(d, lbl) for d, lbl in candidates if d >= today_str]
    if upcoming:
        upcoming.sort(key=lambda pair: pair[0])
        return upcoming[0][0], upcoming[0][1]
    if candidates:
        candidates.sort(key=lambda pair: pair[0], reverse=True)
        return candidates[0][0], candidates[0][1]
    return "", ""


def fetch_upcoming_conferences(today_str: str) -> list[dict[str, Any]]:
    """Fetch upcoming top-tier AI conferences from huggingface/ai-deadlines."""
    results: list[dict[str, Any]] = []
    for slug in TOP_CONFERENCE_SLUGS:
        url = f"https://raw.githubusercontent.com/huggingface/ai-deadlines/main/src/data/conferences/{slug}.yml"
        try:
            raw_yaml = fetch_text(url)
        except (urllib.error.URLError, TimeoutError):
            continue

        for entry in parse_conference_yaml(raw_yaml):
            start = str(entry.get("start", ""))[:10]
            end = str(entry.get("end", start))[:10]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", start):
                continue
            if end < today_str:
                continue

            dl_date, dl_label = extract_next_deadline(entry, today_str)
            city = str(entry.get("city", "")).strip()
            country = str(entry.get("country", "")).strip()
            location = ", ".join(part for part in (city, country) if part)
            title = str(entry["title"]).strip()
            year = int(str(entry["year"]).strip())

            results.append(
                {
                    "id": str(entry.get("id", f"{slug}{str(year)[-2:]}")),
                    "title": title,
                    "year": year,
                    "full_name": str(entry.get("full_name", title)),
                    "field": classify_field(entry.get("tags", []), title),
                    "start": start,
                    "end": end,
                    "date_text": str(entry.get("date", start)),
                    "location": location or "TBA",
                    "deadline_date": dl_date,
                    "deadline_label": dl_label,
                    "link": str(entry.get("link", "")),
                }
            )

    results.sort(key=lambda item: (item["start"], item["title"]))
    return results


def main() -> None:
    """Update indices.json and conferences.json with fallback preservation."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(timezone.utc)
    today_str = now_utc.strftime("%Y-%m-%d")

    existing_indices = load_existing_json(INDICES_PATH, {"indices": {}})
    prev_map: dict[str, Any] = existing_indices.get("indices", {})
    next_map: dict[str, Any] = {}

    for spec in INDEX_SPECS:
        key = spec["key"]
        try:
            next_map[key] = fetch_index_bars(spec, bar_limit=30)
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] Failed to fetch {spec['symbol']}: {exc}")
            if key in prev_map:
                next_map[key] = prev_map[key]

    if next_map:
        indices_out = {
            "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "Yahoo Finance",
            "indices": next_map,
        }
        INDICES_PATH.write_text(
            json.dumps(indices_out, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    existing_confs = load_existing_json(CONFERENCES_PATH, {"conferences": []})
    conferences = fetch_upcoming_conferences(today_str=today_str)
    if conferences:
        conf_out = {
            "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "huggingface/ai-deadlines",
            "conferences": conferences,
        }
        CONFERENCES_PATH.write_text(
            json.dumps(conf_out, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    elif existing_confs.get("conferences"):
        print("[WARN] Kept existing conferences.json because no entries were fetched.")


if __name__ == "__main__":
    main()