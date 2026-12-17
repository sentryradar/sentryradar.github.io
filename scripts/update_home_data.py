"""Fetch 3-month daily OHLC for 7 global indices and upcoming AI/Health conferences."""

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
    {"key": "US_SP500", "country": "미국", "name": "S&P 500", "symbol": "^GSPC"},
    {"key": "US_NASDAQ", "country": "미국", "name": "나스닥", "symbol": "^IXIC"},
    {"key": "US_RUT", "country": "미국", "name": "러셀 2000", "symbol": "^RUT"},
    {"key": "KR_KOSPI", "country": "한국", "name": "코스피", "symbol": "^KS11"},
    {"key": "KR_KOSDAQ", "country": "한국", "name": "코스닥", "symbol": "^KQ11"},
    {"key": "JP_N225", "country": "일본", "name": "니케이 225", "symbol": "^N225"},
    {"key": "CN_SSE", "country": "중국", "name": "상하이종합", "symbol": "000001.SS"},
]

DEADLINE_SLUGS: tuple[str, ...] = (
    "aaai",
    "icassp",
    "iclr",
    "cvpr",
    "neurips",
    "icml",
    "iccv",
    "eccv",
    "chil",
    "miccai",
    "interspeech",
    "aistats",
)

FIELD_BY_TITLE: dict[str, str] = {
    "AAAI": "AI·ML",
    "ICLR": "AI·ML",
    "NEURIPS": "AI·ML",
    "ICML": "AI·ML",
    "AISTATS": "AI·ML",
    "CVPR": "CV",
    "ICCV": "CV",
    "ECCV": "CV",
    "MICCAI": "CV",
    "ICASSP": "Signal",
    "INTERSPEECH": "Signal",
    "MLHC": "Healthcare",
    "CINC": "Healthcare",
    "EMBC": "Healthcare",
    "CHIL": "Healthcare",
    "IEEE BHI": "Healthcare",
}

CURATED_BASELINES: list[dict[str, Any]] = [
    {
        "id": "aaai27",
        "title": "AAAI",
        "year": 2027,
        "full_name": "AAAI Conference on Artificial Intelligence",
        "field": "AI·ML",
        "start": "2027-02-16",
        "end": "2027-02-23",
        "date_text": "2027-02-16 ~ 2027-02-23",
        "location": "Montréal, Canada",
        "deadline_date": "2026-12-14",
        "deadline_label": "Camera-ready deadline",
        "link": "https://aaai.org/conference/aaai/aaai-27/",
    },
    {
        "id": "iclr27",
        "title": "ICLR",
        "year": 2027,
        "full_name": "International Conference on Learning Representations",
        "field": "AI·ML",
        "start": "2027-04-26",
        "end": "2027-04-30",
        "date_text": "2027-04-26 ~ 2027-04-30",
        "location": "San Francisco, USA",
        "deadline_date": "2026-12-16",
        "deadline_label": "Final Decisions",
        "link": "https://iclr.cc/Conferences/2027",
    },
    {
        "id": "aistats27",
        "title": "AISTATS",
        "year": 2027,
        "full_name": "International Conference on Artificial Intelligence and Statistics",
        "field": "AI·ML",
        "start": "2027-05-03",
        "end": "2027-05-06",
        "date_text": "2027-05-03 ~ 2027-05-06",
        "location": "Montreal, Canada",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://aistats.org/",
    },
    {
        "id": "icassp27",
        "title": "ICASSP",
        "year": 2027,
        "full_name": "IEEE International Conference on Acoustics, Speech, and Signal Processing",
        "field": "Signal",
        "start": "2027-05-16",
        "end": "2027-05-21",
        "date_text": "2027-05-16 ~ 2027-05-21",
        "location": "Toronto, Canada",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://2027.ieeeicassp.org/",
    },
    {
        "id": "cvpr27",
        "title": "CVPR",
        "year": 2027,
        "full_name": "IEEE/CVF Conference on Computer Vision and Pattern Recognition",
        "field": "CV",
        "start": "2027-06-19",
        "end": "2027-06-26",
        "date_text": "2027-06-19 ~ 2027-06-26",
        "location": "Seattle, USA",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://cvpr.thecvf.com/",
    },
    {
        "id": "chil27",
        "title": "CHIL",
        "year": 2027,
        "full_name": "AHLI Conference on Health, Inference, and Learning",
        "field": "Healthcare",
        "start": "2027-06-28",
        "end": "2027-06-30",
        "date_text": "2027-06-28 ~ 2027-06-30",
        "location": "Chicago, USA",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://chil.ahli.cc/",
    },
    {
        "id": "embc27",
        "title": "EMBC",
        "year": 2027,
        "full_name": "IEEE Engineering in Medicine and Biology Society Conference",
        "field": "Healthcare",
        "start": "2027-07-11",
        "end": "2027-07-15",
        "date_text": "2027-07-11 ~ 2027-07-15",
        "location": "Singapore",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://embc.embs.org/2027/",
    },
    {
        "id": "icml27",
        "title": "ICML",
        "year": 2027,
        "full_name": "International Conference on Machine Learning",
        "field": "AI·ML",
        "start": "2027-07-31",
        "end": "2027-08-06",
        "date_text": "2027-07-31 ~ 2027-08-06",
        "location": "Rio de Janeiro, Brazil",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://icml.cc/",
    },
    {
        "id": "mlhc27",
        "title": "MLHC",
        "year": 2027,
        "full_name": "Machine Learning for Healthcare Conference",
        "field": "Healthcare",
        "start": "2027-08-11",
        "end": "2027-08-13",
        "date_text": "2027-08-11 ~ 2027-08-13",
        "location": "Zurich, Switzerland",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://www.mlforhc.org/",
    },
    {
        "id": "interspeech27",
        "title": "INTERSPEECH",
        "year": 2027,
        "full_name": "Annual Conference of the International Speech Communication Association",
        "field": "Signal",
        "start": "2027-08-29",
        "end": "2027-09-02",
        "date_text": "2027-08-29 ~ 2027-09-02",
        "location": "São Paulo, Brazil",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://www.isca-speech.org/",
    },
    {
        "id": "cinc27",
        "title": "CinC",
        "year": 2027,
        "full_name": "Computing in Cardiology",
        "field": "Healthcare",
        "start": "2027-09-19",
        "end": "2027-09-22",
        "date_text": "2027-09-19 ~ 2027-09-22",
        "location": "Auckland, New Zealand",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://cinc.org/",
    },
    {
        "id": "miccai27",
        "title": "MICCAI",
        "year": 2027,
        "full_name": "International Conference on Medical Image Computing and Computer-Assisted Intervention",
        "field": "CV",
        "start": "2027-09-27",
        "end": "2027-10-01",
        "date_text": "2027-09-27 ~ 2027-10-01",
        "location": "Auckland, New Zealand",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://conferences.miccai.org/",
    },
    {
        "id": "iccv27",
        "title": "ICCV",
        "year": 2027,
        "full_name": "IEEE/CVF International Conference on Computer Vision",
        "field": "CV",
        "start": "2027-10-02",
        "end": "2027-10-08",
        "date_text": "2027-10-02 ~ 2027-10-08",
        "location": "Hong Kong, China",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://iccv.thecvf.com/",
    },
    {
        "id": "neurips27",
        "title": "NeurIPS",
        "year": 2027,
        "full_name": "Conference on Neural Information Processing Systems",
        "field": "AI·ML",
        "start": "",
        "end": "",
        "date_text": "2027년 12월 예정 (세부 일정 발표 대기)",
        "location": "Europe (도시 미정)",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://neurips.cc/",
    },
    {
        "id": "bhi27",
        "title": "IEEE BHI",
        "year": 2027,
        "full_name": "IEEE-EMBS International Conference on Biomedical and Health Informatics",
        "field": "Healthcare",
        "start": "",
        "end": "",
        "date_text": "2027년 예정 (세부 일정 발표 대기)",
        "location": "TBA",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://www.embs.org/",
    },
    {
        "id": "eccv28",
        "title": "ECCV",
        "year": 2028,
        "full_name": "European Conference on Computer Vision",
        "field": "CV",
        "start": "",
        "end": "",
        "date_text": "2028년 9월 예정 (격년제 · 일정 발표 대기)",
        "location": "Europe (도시 미정)",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://ecva.net/",
    },
]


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


def fetch_index_bars(spec: dict[str, str], bar_limit: int = 135) -> dict[str, Any]:
    """Fetch 3-month daily OHLC bars for one index from Yahoo Finance Chart API."""
    encoded = urllib.parse.quote(spec["symbol"], safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?range=6mo&interval=1d"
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
        "high_6m": max(bar["high"] for bar in bars),
        "low_6m": min(bar["low"] for bar in bars),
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


def fetch_merged_conferences(today_str: str) -> list[dict[str, Any]]:
    """Merge live ai-deadlines data with curated upcoming target conferences."""
    merged: dict[str, dict[str, Any]] = {
        item["title"].upper(): dict(item) for item in CURATED_BASELINES
    }

    for slug in DEADLINE_SLUGS:
        url = f"https://raw.githubusercontent.com/huggingface/ai-deadlines/main/src/data/conferences/{slug}.yml"
        try:
            raw_yaml = fetch_text(url)
        except (urllib.error.URLError, TimeoutError):
            continue

        for entry in parse_conference_yaml(raw_yaml):
            start = str(entry.get("start", ""))[:10]
            end = str(entry.get("end", start))[:10]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", start) or end < today_str:
                continue

            title = str(entry["title"]).strip()
            key = title.upper()
            year = int(str(entry["year"]).strip())
            dl_date, dl_label = extract_next_deadline(entry, today_str)
            city = str(entry.get("city", "")).strip()
            country = str(entry.get("country", "")).strip()
            location = ", ".join(part for part in (city, country) if part)

            merged[key] = {
                "id": str(entry.get("id", f"{slug}{str(year)[-2:]}")),
                "title": key if key == "INTERSPEECH" else title,
                "year": year,
                "full_name": str(entry.get("full_name", title)),
                "field": FIELD_BY_TITLE.get(key, "AI·ML"),
                "start": start,
                "end": end,
                "date_text": f"{start} ~ {end}",
                "location": location or "TBA",
                "deadline_date": dl_date,
                "deadline_label": dl_label,
                "link": str(entry.get("link", "")),
            }

    items = [
        item for item in merged.values() if not item["end"] or item["end"] >= today_str
    ]
    items.sort(key=lambda item: (item["start"] or "9999-12-31", item["year"], item["title"]))
    return items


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
            next_map[key] = fetch_index_bars(spec, bar_limit=135)
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] Failed to fetch {spec['symbol']}: {exc}")
            if key in prev_map:
                next_map[key] = prev_map[key]

    if next_map:
        INDICES_PATH.write_text(
            json.dumps(
                {
                    "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "source": "Yahoo Finance",
                    "indices": next_map,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    conferences = fetch_merged_conferences(today_str=today_str)
    if conferences:
        CONFERENCES_PATH.write_text(
            json.dumps(
                {
                    "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "source": "huggingface/ai-deadlines + official schedules",
                    "conferences": conferences,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()