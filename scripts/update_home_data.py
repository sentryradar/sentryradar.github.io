"""Fetch 62 global indices, commodities, FX, and sovereign rates + AI conferences."""

from __future__ import annotations

import csv
import io
import json
import math
import os
import re
import statistics
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
INDICES_DIR = DATA_DIR / "indices"
INDICES_META_PATH = DATA_DIR / "indices_meta.json"
CONFERENCES_PATH = DATA_DIR / "conferences.json"

INDEX_SPECS: list[dict[str, Any]] = [
    # Equity (28, Global first as default, then Korea)
    {"key": "GLOBAL_W1DOW", "category": "equity", "country": "", "name": "다우존스 글로벌", "symbol": "^W1DOW", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "KR_KOSPI", "category": "equity", "country": "한국", "name": "코스피", "symbol": "^KS11", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "KR"},
    {"key": "KR_KOSDAQ", "category": "equity", "country": "한국", "name": "코스닥", "symbol": "^KQ11", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "KR"},
    {"key": "US_SP500", "category": "equity", "country": "미국", "name": "S&P 500", "symbol": "^GSPC", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_NDX", "category": "equity", "country": "미국", "name": "나스닥 100", "symbol": "^NDX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_DOW", "category": "equity", "country": "미국", "name": "다우", "symbol": "^DJI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_RUT", "category": "equity", "country": "미국", "name": "러셀 2000", "symbol": "^RUT", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_SOX", "category": "equity", "country": "미국", "name": "필라델피아 반도체", "symbol": "^SOX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_VIX", "category": "equity", "country": "미국", "name": "VIX", "symbol": "^VIX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "JP_N225", "category": "equity", "country": "일본", "name": "니케이 225", "symbol": "^N225", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "JP"},
    {"key": "CN_SSE", "category": "equity", "country": "중국", "name": "상하이종합", "symbol": "000001.SS", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "CN"},
    {"key": "CN_SZSE", "category": "equity", "country": "중국", "name": "선전성분", "symbol": "399001.SZ", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "CN"},
    {"key": "HK_HSI", "category": "equity", "country": "홍콩", "name": "항셍", "symbol": "^HSI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "HK"},
    {"key": "TW_TWII", "category": "equity", "country": "대만", "name": "가권", "symbol": "^TWII", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "TW"},
    {"key": "IN_NIFTY", "category": "equity", "country": "인도", "name": "Nifty 50", "symbol": "^NSEI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "IN"},
    {"key": "AU_ASX200", "category": "equity", "country": "호주", "name": "ASX 200", "symbol": "^AXJO", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "AU"},
    {"key": "SG_STI", "category": "equity", "country": "싱가포르", "name": "STI", "symbol": "^STI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "SG"},
    {"key": "ID_IDX", "category": "equity", "country": "인도네시아", "name": "IDX", "symbol": "^JKSE", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "ID"},
    {"key": "MY_KLCI", "category": "equity", "country": "말레이시아", "name": "KLCI", "symbol": "^KLSE", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "MY"},
    {"key": "EU_STOXX50", "category": "equity", "country": "유로존", "name": "유로 Stoxx 50", "symbol": "^STOXX50E", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "EU"},
    {"key": "DE_DAX", "category": "equity", "country": "독일", "name": "DAX", "symbol": "^GDAXI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "DE"},
    {"key": "GB_FTSE", "category": "equity", "country": "영국", "name": "FTSE 100", "symbol": "^FTSE", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "GB"},
    {"key": "FR_CAC40", "category": "equity", "country": "프랑스", "name": "CAC 40", "symbol": "^FCHI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "FR"},
    {"key": "NL_AEX", "category": "equity", "country": "네덜란드", "name": "AEX", "symbol": "^AEX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "NL"},
    {"key": "ES_IBEX", "category": "equity", "country": "스페인", "name": "IBEX 35", "symbol": "^IBEX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "ES"},
    {"key": "IT_MIB", "category": "equity", "country": "이탈리아", "name": "FTSE MIB", "symbol": "FTSEMIB.MI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "IT"},
    {"key": "BR_BVSP", "category": "equity", "country": "브라질", "name": "보베스파", "symbol": "^BVSP", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "BR"},
    {"key": "CA_TSX", "category": "equity", "country": "캐나다", "name": "S&P/TSX", "symbol": "^GSPTSE", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "CA"},

    # Commodity (12, free-rotating globe)
    {"key": "CMD_GOLD", "category": "commodity", "country": "원자재", "name": "금", "symbol": "GC=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_SILVER", "category": "commodity", "country": "원자재", "name": "은", "symbol": "SI=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_COPPER", "category": "commodity", "country": "원자재", "name": "구리", "symbol": "HG=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_WTI", "category": "commodity", "country": "원자재", "name": "WTI", "symbol": "CL=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_BRENT", "category": "commodity", "country": "원자재", "name": "브렌트유", "symbol": "BZ=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_NATGAS", "category": "commodity", "country": "원자재", "name": "천연가스", "symbol": "NG=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_PLATINUM", "category": "commodity", "country": "원자재", "name": "백금", "symbol": "PL=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_PALLADIUM", "category": "commodity", "country": "원자재", "name": "팔라듐", "symbol": "PA=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_WHEAT", "category": "commodity", "country": "원자재", "name": "밀", "symbol": "ZW=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_CORN", "category": "commodity", "country": "원자재", "name": "옥수수", "symbol": "ZC=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_SOYBEAN", "category": "commodity", "country": "원자재", "name": "대두", "symbol": "ZS=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "CMD_COFFEE", "category": "commodity", "country": "원자재", "name": "커피", "symbol": "KC=F", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},

    # FX (7, 2-country great-circle arc or US pin for DXY)
    {"key": "FX_DXY", "category": "fx", "country": "글로벌", "name": "달러 인덱스", "symbol": "DX-Y.NYB", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "FX_USDKRW", "category": "fx", "country": "환율", "name": "원/달러", "symbol": "KRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["US", "KR"]},
    {"key": "FX_USDJPY", "category": "fx", "country": "환율", "name": "엔/달러", "symbol": "JPY=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["US", "JP"]},
    {"key": "FX_USDCNY", "category": "fx", "country": "환율", "name": "위안/달러", "symbol": "CNY=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["US", "CN"]},
    {"key": "FX_EURUSD", "category": "fx", "country": "환율", "name": "유로/달러", "symbol": "EURUSD=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["EU", "US"]},
    {"key": "FX_JPYKRW", "category": "fx", "country": "환율", "name": "엔/원", "symbol": "JPYKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["JP", "KR"]},
    {"key": "FX_EURKRW", "category": "fx", "country": "환율", "name": "유로/원", "symbol": "EURKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["EU", "KR"]},

    # Policy Rates (10 countries via BIS official daily API, Korea first)
    {"key": "POLICY_KR", "category": "policy", "country": "한국", "name": "", "symbol": "KR", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "POLICY_US", "category": "policy", "country": "미국", "name": "", "symbol": "US", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "POLICY_EU", "category": "policy", "country": "유로존", "name": "", "symbol": "XM", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "POLICY_JP", "category": "policy", "country": "일본", "name": "", "symbol": "JP", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "POLICY_GB", "category": "policy", "country": "영국", "name": "", "symbol": "GB", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "GB"},
    {"key": "POLICY_CN", "category": "policy", "country": "중국", "name": "", "symbol": "CN", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "CN"},
    {"key": "POLICY_CA", "category": "policy", "country": "캐나다", "name": "", "symbol": "CA", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "CA"},
    {"key": "POLICY_AU", "category": "policy", "country": "호주", "name": "", "symbol": "AU", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "AU"},
    {"key": "POLICY_BR", "category": "policy", "country": "브라질", "name": "", "symbol": "BR", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "BR"},
    {"key": "POLICY_IN", "category": "policy", "country": "인도", "name": "", "symbol": "IN", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "IN"},

    # Sovereign Bond Yields (ordered per country as (2)3/5/10/30)
    {"key": "RATE_KR3Y", "category": "bond", "country": "한국", "name": "3년", "symbol": "817Y002/D/010200000", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_KR5Y", "category": "bond", "country": "한국", "name": "5년", "symbol": "817Y002/D/010200001", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_KR10Y", "category": "bond", "country": "한국", "name": "10년", "symbol": "817Y002/D/010210000", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_KR30Y", "category": "bond", "country": "한국", "name": "30년", "symbol": "817Y002/D/010230000", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_US2Y", "category": "bond", "country": "미국", "name": "2년", "symbol": "DGS2", "source": "fred", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_US5Y", "category": "bond", "country": "미국", "name": "5년", "symbol": "^FVX", "source": "yahoo", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_US10Y", "category": "bond", "country": "미국", "name": "10년", "symbol": "^TNX", "source": "yahoo", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_US30Y", "category": "bond", "country": "미국", "name": "30년", "symbol": "^TYX", "source": "yahoo", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_JP2Y", "category": "bond", "country": "일본", "name": "2년", "symbol": "2Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_JP5Y", "category": "bond", "country": "일본", "name": "5년", "symbol": "5Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_JP10Y", "category": "bond", "country": "일본", "name": "10년", "symbol": "10Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_JP30Y", "category": "bond", "country": "일본", "name": "30년", "symbol": "30Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_EU2Y", "category": "bond", "country": "유로존", "name": "2년", "symbol": "SR_2Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "RATE_EU5Y", "category": "bond", "country": "유로존", "name": "5년", "symbol": "SR_5Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "RATE_EU10Y", "category": "bond", "country": "유로존", "name": "10년", "symbol": "SR_10Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "RATE_EU30Y", "category": "bond", "country": "유로존", "name": "30년", "symbol": "SR_30Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "RATE_DE10Y", "category": "bond", "country": "독일", "name": "10년", "symbol": "IRLTLT01DEM156N", "source": "fred", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "DE"},
    {"key": "RATE_GB10Y", "category": "bond", "country": "영국", "name": "10년", "symbol": "IRLTLT01GBM156N", "source": "fred", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "GB"},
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
        "location": "Boston, USA",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://chil.ahli.cc/",
    },
    {
        "id": "icml27",
        "title": "ICML",
        "year": 2027,
        "full_name": "International Conference on Machine Learning",
        "field": "AI·ML",
        "start": "2027-07-18",
        "end": "2027-07-24",
        "date_text": "2027-07-18 ~ 2027-07-24",
        "location": "Honolulu, Hawaii, USA",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://icml.cc/",
    },
    {
        "id": "embc27",
        "title": "EMBC",
        "year": 2027,
        "full_name": "IEEE Engineering in Medicine & Biology Conference",
        "field": "Healthcare",
        "start": "2027-07-19",
        "end": "2027-07-23",
        "date_text": "2027-07-19 ~ 2027-07-23",
        "location": "Glasgow, UK",
        "deadline_date": "",
        "deadline_label": "",
        "link": "https://embc.embs.org/2027/",
    },
    {
        "id": "mlhc27",
        "title": "MLHC",
        "year": 2027,
        "full_name": "Machine Learning for Healthcare Conference",
        "field": "Healthcare",
        "start": "2027-08-12",
        "end": "2027-08-14",
        "date_text": "2027-08-12 ~ 2027-08-14",
        "location": "TBA",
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


def _round_val(val: float, spec: dict[str, Any]) -> float:
    """Round price/rate according to asset precision."""
    if spec.get("symbol") == "EURUSD=X":
        return round(float(val), 4)
    if spec.get("category") in ("rate", "policy", "bond"):
        return round(float(val), 3)
    return round(float(val), 2)


def sanitize_ohlc_bars(bars: list[dict[str, Any]], spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Remove or repair Yahoo Finance bad ticks using a local rolling median."""
    cat = spec.get("category", "")
    if cat not in ("equity", "commodity", "fx") or len(bars) < 5:
        return bars

    is_fx = cat == "fx"
    is_wti = spec.get("key") == "CMD_WTI"
    high_ratio = 1.65 if is_fx else 2.50
    low_ratio = 0.60 if is_fx else 0.40
    half_win = 12

    global_med = 0.0
    if is_fx:
        pos_closes = [float(b.get("close", 0.0)) for b in bars if float(b.get("close", 0.0)) > 0.0]
        if pos_closes:
            global_med = statistics.median(pos_closes)

    cleaned: list[dict[str, Any]] = []
    n = len(bars)
    for idx, bar in enumerate(bars):
        t = str(bar.get("time", ""))
        if is_wti and t.startswith("2020-04"):
            cleaned.append(dict(bar))
            continue

        lo_idx = max(0, idx - half_win)
        hi_idx = min(n, idx + half_win + 1)
        neighbors = [
            float(bars[j]["close"])
            for j in range(lo_idx, hi_idx)
            if float(bars[j].get("close", 0.0)) > 0.0
            and (not is_fx or global_med <= 0.0 or (global_med * 0.25 <= float(bars[j]["close"]) <= global_med * 4.0))
        ]
        if not neighbors:
            if is_fx and global_med > 0.0:
                neighbors = [global_med]
            else:
                cleaned.append(dict(bar))
                continue
        med = statistics.median(neighbors)
        if med <= 0.0:
            cleaned.append(dict(bar))
            continue

        o = float(bar["open"])
        h = float(bar["high"])
        l = float(bar["low"])
        c = float(bar["close"])
        max_ok = med * high_ratio
        min_ok = med * low_ratio

        if c <= 0.0 or c > max_ok or c < min_ok:
            continue

        if o <= 0.0 or o > max_ok or o < min_ok:
            prev_c = float(cleaned[-1]["close"]) if cleaned else c
            o = prev_c if (min_ok <= prev_c <= max_ok) else c

        if h <= 0.0 or h > max_ok or h < min_ok:
            h = max(o, c)
        if l <= 0.0 or l > max_ok or l < min_ok:
            l = min(o, c)

        h = max(h, o, c)
        l = min(l, o, c)
        cleaned.append(
            {
                "time": t,
                "open": _round_val(o, spec),
                "high": _round_val(h, spec),
                "low": _round_val(l, spec),
                "close": _round_val(c, spec),
            }
        )

    return cleaned


def _to_weekly_bars(daily_bars: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate sorted daily bars into ISO-week OHLC bars."""
    buckets: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for bar in daily_bars:
        dt = datetime.strptime(bar["time"], "%Y-%m-%d")
        iso = dt.isocalendar()
        buckets.setdefault((iso.year, iso.week), []).append(bar)
    weekly: list[dict[str, Any]] = []
    for key in sorted(buckets.keys()):
        grp = buckets[key]
        weekly.append(
            {
                "time": grp[-1]["time"],
                "open": grp[0]["open"],
                "high": max(b["high"] for b in grp),
                "low": min(b["low"] for b in grp),
                "close": grp[-1]["close"],
            }
        )
    return weekly


def _series_to_bars(points: list[tuple[str, float]], spec: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Convert sorted (YYYY-MM-DD, float) points into daily and weekly OHLC-shaped bars."""
    dedup: dict[str, dict[str, Any]] = {}
    for dt_str, raw_v in points:
        v = _round_val(raw_v, spec)
        dedup[dt_str] = {"time": dt_str, "open": v, "high": v, "low": v, "close": v}
    all_bars = [dedup[k] for k in sorted(dedup.keys())]
    daily = all_bars[-265:]
    weekly = _to_weekly_bars(all_bars)
    return daily, weekly


def _parse_chart_bars(spec: dict[str, Any], range_arg: str, interval_arg: str) -> list[dict[str, Any]]:
    """Fetch deduplicated OHLC bars from Yahoo Finance Chart API for a given range/interval."""
    encoded = urllib.parse.quote(str(spec["symbol"]), safe="")
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}"
        f"?range={range_arg}&interval={interval_arg}"
    )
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
            "open": _round_val(float(o_val), spec),
            "high": _round_val(float(h_val), spec),
            "low": _round_val(float(l_val), spec),
            "close": _round_val(float(c_val), spec),
        }

    return [dedup_bars[k] for k in sorted(dedup_bars.keys())]


def _fetch_ecos_series(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch Bank of Korea ECOS yield or base rate series."""
    ecos_key = os.getenv("ECOS_API_KEY", "").strip()
    if not ecos_key:
        raise RuntimeError("ECOS_API_KEY is not set")
    stat_code, cycle, item_code = str(spec["symbol"]).split("/")
    now_utc = datetime.now(timezone.utc)
    if cycle == "D":
        start_str = (now_utc - timedelta(days=3650)).strftime("%Y%m%d")
        end_str = now_utc.strftime("%Y%m%d")
    else:
        start_str = (now_utc - timedelta(days=3650)).strftime("%Y%m")
        end_str = now_utc.strftime("%Y%m")
    url = (
        f"https://ecos.bok.or.kr/api/StatisticSearch/{ecos_key}/json/kr/1/4000/"
        f"{stat_code}/{cycle}/{start_str}/{end_str}/{item_code}"
    )
    payload = json.loads(fetch_text(url, timeout=20))
    rows = payload.get("StatisticSearch", {}).get("row", [])
    points: list[tuple[str, float]] = []
    for row in rows:
        t = str(row.get("TIME", "")).strip()
        v_str = str(row.get("DATA_VALUE", "")).strip()
        if not t or not v_str:
            continue
        try:
            val = float(v_str)
        except ValueError:
            continue
        if len(t) == 8:
            dt_str = f"{t[:4]}-{t[4:6]}-{t[6:8]}"
        elif len(t) == 6:
            dt_str = f"{t[:4]}-{t[4:6]}-01"
        else:
            continue
        points.append((dt_str, val))
    return _series_to_bars(points, spec)


_MOF_CACHE: dict[str, list[tuple[str, float]]] = {}


def _load_mof_cache() -> dict[str, list[tuple[str, float]]]:
    """Fetch and parse Japan Ministry of Finance JGB daily yield CSVs once per run."""
    if _MOF_CACHE:
        return _MOF_CACHE
    urls = (
        "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/historical/jgbcme_all.csv",
        "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/jgbcme.csv",
    )
    by_tenor: dict[str, dict[str, float]] = {"2Y": {}, "5Y": {}, "10Y": {}, "30Y": {}}
    for url in urls:
        try:
            text = fetch_text(url, timeout=20)
        except Exception:  # noqa: BLE001
            continue
        reader = csv.reader(io.StringIO(text))
        col_map: dict[str, int] = {}
        for row in reader:
            if not row:
                continue
            if not col_map:
                upper = [c.strip().upper() for c in row]
                if "DATE" in upper and "10Y" in upper:
                    for idx, name in enumerate(upper):
                        if name in ("2Y", "5Y", "10Y", "30Y"):
                            col_map[name] = idx
                continue
            raw_date = row[0].strip()
            dt_str = ""
            for fmt in ("%Y/%m/%d", "%Y-%m-%d"):
                try:
                    dt_str = datetime.strptime(raw_date, fmt).strftime("%Y-%m-%d")
                    break
                except ValueError:
                    continue
            if not dt_str:
                continue
            for tenor, col_idx in col_map.items():
                if col_idx < len(row):
                    raw_val = row[col_idx].strip()
                    if raw_val and raw_val not in ("-", "N/A"):
                        try:
                            by_tenor[tenor][dt_str] = float(raw_val)
                        except ValueError:
                            pass
    for tenor, mapping in by_tenor.items():
        _MOF_CACHE[tenor] = sorted(mapping.items(), key=lambda x: x[0])
    return _MOF_CACHE


def _fetch_mof_series(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return daily and weekly bars for a Japan MOF JGB tenor."""
    cache = _load_mof_cache()
    pts = cache.get(str(spec["symbol"]), [])
    return _series_to_bars(pts, spec)


def _fetch_ecb_series(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch Euro area AAA sovereign yield curve series from ECB SDMX API."""
    tenor = str(spec["symbol"])
    start_period = (datetime.now(timezone.utc) - timedelta(days=3650)).strftime("%Y-%m-%d")
    url = (
        f"https://data-api.ecb.europa.eu/service/data/YC/"
        f"B.U2.EUR.4F.G_N_A.SV_C_YM.{tenor}?startPeriod={start_period}&format=csvdata"
    )
    text = fetch_text(url, timeout=20)
    reader = csv.DictReader(io.StringIO(text))
    points: list[tuple[str, float]] = []
    for row in reader:
        dt_str = str(row.get("TIME_PERIOD", "")).strip()
        val_str = str(row.get("OBS_VALUE", "")).strip()
        if not dt_str or not val_str:
            continue
        try:
            points.append((dt_str[:10], float(val_str)))
        except ValueError:
            continue
    return _series_to_bars(points, spec)


def _fetch_fred_series(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch official rate/yield observations from FRED API."""
    fred_key = os.getenv("FRED_API_KEY", "").strip()
    if not fred_key:
        raise RuntimeError("FRED_API_KEY is not set")
    series_id = urllib.parse.quote(str(spec["symbol"]), safe="")
    obs_start = (datetime.now(timezone.utc) - timedelta(days=3650)).strftime("%Y-%m-%d")
    url = (
        f"https://api.stlouisfed.org/fred/series/observations"
        f"?series_id={series_id}&api_key={fred_key}&file_type=json"
        f"&observation_start={obs_start}&sort_order=asc"
    )
    payload = json.loads(fetch_text(url, timeout=20))
    points: list[tuple[str, float]] = []
    for obs in payload.get("observations", []):
        dt_str = str(obs.get("date", "")).strip()
        val_str = str(obs.get("value", "")).strip()
        if not dt_str or not val_str or val_str == ".":
            continue
        try:
            points.append((dt_str[:10], float(val_str)))
        except ValueError:
            continue
    return _series_to_bars(points, spec)


_BIS_CACHE: dict[str, list[tuple[str, float]]] = {}


def _fetch_bis_policy_series(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch official central bank daily policy rates from BIS SDMX CSV API."""
    if not _BIS_CACHE:
        start_period = (datetime.now(timezone.utc) - timedelta(days=3650)).strftime("%Y-%m-%d")
        url = (
            f"https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/"
            f"D.KR+US+XM+JP+GB+CN+CA+AU+BR+IN?startPeriod={start_period}&format=csv"
        )
        text = fetch_text(url, timeout=25)
        reader = csv.DictReader(io.StringIO(text))
        grouped: dict[str, dict[str, float]] = {}
        for row in reader:
            area = str(row.get("REF_AREA", "")).strip()
            dt_str = str(row.get("TIME_PERIOD", "")).strip()
            val_str = str(row.get("OBS_VALUE", "")).strip()
            if not area or not dt_str or not val_str:
                continue
            try:
                val = float(val_str)
                if math.isfinite(val):
                    grouped.setdefault(area, {})[dt_str[:10]] = val
            except ValueError:
                continue
        for area, mp in grouped.items():
            _BIS_CACHE[area] = sorted(mp.items(), key=lambda x: x[0])

    pts = _BIS_CACHE.get(str(spec["symbol"]), [])
    return _series_to_bars(pts, spec)


def fetch_symbol_dataset(spec: dict[str, Any]) -> dict[str, Any]:
    """Fetch daily, 10y weekly, and max monthly bars from Yahoo, ECOS, MOF, ECB, FRED, or BIS."""
    source = spec.get("source", "yahoo")
    monthly_bars: list[dict[str, Any]] = []
    if source == "yahoo":
        daily_bars = sanitize_ohlc_bars(_parse_chart_bars(spec, "1y", "1d")[-265:], spec)
        weekly_bars = sanitize_ohlc_bars(_parse_chart_bars(spec, "10y", "1wk"), spec)
        monthly_bars = sanitize_ohlc_bars(_parse_chart_bars(spec, "max", "1mo"), spec)
        if daily_bars and (not monthly_bars or daily_bars[-1]["time"] > monthly_bars[-1]["time"]):
            monthly_bars.append(daily_bars[-1])
    elif source == "ecos":
        daily_bars, weekly_bars = _fetch_ecos_series(spec)
        monthly_bars = weekly_bars
    elif source == "mof":
        daily_bars, weekly_bars = _fetch_mof_series(spec)
        monthly_bars = weekly_bars
    elif source == "ecb":
        daily_bars, weekly_bars = _fetch_ecb_series(spec)
        monthly_bars = weekly_bars
    elif source == "fred":
        daily_bars, weekly_bars = _fetch_fred_series(spec)
        monthly_bars = weekly_bars
    elif source == "bis":
        daily_bars, weekly_bars = _fetch_bis_policy_series(spec)
        monthly_bars = weekly_bars
    else:
        raise ValueError(f"Unsupported source: {source}")

    if len(daily_bars) < 2:
        raise ValueError(f"Insufficient daily bars for {spec['symbol']}")

    last_bar = daily_bars[-1]
    prev_bar = daily_bars[-2]
    change = _round_val(last_bar["close"] - prev_bar["close"], spec)
    change_pct = round((change / prev_bar["close"]) * 100.0, 2) if prev_bar["close"] else 0.0

    return {
        "key": spec["key"],
        "category": spec["category"],
        "country": spec["country"],
        "name": spec["name"],
        "symbol": spec["symbol"],
        "chartType": spec.get("chartType", "candlestick"),
        "unit": spec.get("unit", ""),
        "globeMode": spec.get("globeMode", "free"),
        "globeCode": spec.get("globeCode", ""),
        "globePair": spec.get("globePair", []),
        "last_date": last_bar["time"],
        "last_close": last_bar["close"],
        "prev_close": prev_bar["close"],
        "change": change,
        "change_pct": change_pct,
        "daily_bars": daily_bars,
        "weekly_bars": weekly_bars,
        "monthly_bars": monthly_bars,
    }


def strip_quotes(value: str) -> str:
    """Trim surrounding whitespace and matching quotes from scalar strings."""
    cleaned = value.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
        return cleaned[1:-1].strip()
    return cleaned


def parse_conference_yaml(raw_yaml: str) -> list[dict[str, Any]]:
    """Parse ai-deadlines conference YAML entries without external dependencies."""
    blocks = re.split(r"(?m)^-\s+", raw_yaml.strip())
    parsed: list[dict[str, Any]] = []

    for block in blocks:
        if not block.strip() or block.lstrip().startswith("#"):
            continue
        lines = block.splitlines()
        entry: dict[str, Any] = {"deadlines": []}
        in_deadlines = False
        current_deadline: dict[str, str] | None = None

        for idx, line in enumerate(lines):
            raw_line = ("  " + line) if idx == 0 else line
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue

            indent = len(raw_line) - len(raw_line.lstrip(" "))
            if indent <= 2 and not stripped.startswith("-"):
                in_deadlines = False
                current_deadline = None
                if ":" in stripped:
                    key, val = stripped.split(":", 1)
                    k_clean = key.strip()
                    v_clean = strip_quotes(val)
                    if k_clean == "deadlines":
                        in_deadlines = True
                    elif v_clean:
                        entry[k_clean] = v_clean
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
    """Update per-symbol indices/*.json, indices_meta.json, and conferences.json."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    INDICES_DIR.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(timezone.utc)
    today_str = now_utc.strftime("%Y-%m-%d")

    prev_meta = load_existing_json(INDICES_META_PATH, {"items": []})
    prev_by_key = {
        str(item.get("key")): item
        for item in prev_meta.get("items", [])
        if isinstance(item, dict) and item.get("key")
    }
    meta_items: list[dict[str, Any]] = []

    for spec in INDEX_SPECS:
        key = spec["key"]
        symbol_path = INDICES_DIR / f"{key}.json"
        try:
            dataset = fetch_symbol_dataset(spec)
            symbol_path.write_text(
                json.dumps(dataset, ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
            meta_items.append(
                {
                    "key": dataset["key"],
                    "category": dataset["category"],
                    "country": dataset["country"],
                    "name": dataset["name"],
                    "symbol": dataset["symbol"],
                    "chartType": dataset["chartType"],
                    "unit": dataset["unit"],
                    "globeMode": dataset["globeMode"],
                    "globeCode": dataset["globeCode"],
                    "globePair": dataset["globePair"],
                    "last_date": dataset["last_date"],
                    "last_close": dataset["last_close"],
                    "change": dataset["change"],
                    "change_pct": dataset["change_pct"],
                }
            )
            print(
                f"[OK] {key} ({spec['symbol']}): "
                f"1y={len(dataset['daily_bars'])}, max_wk={len(dataset['weekly_bars'])}"
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] Failed to fetch {spec['symbol']}: {exc}")
            if key in prev_by_key:
                meta_items.append(prev_by_key[key])

    if meta_items:
        INDICES_META_PATH.write_text(
            json.dumps(
                {
                    "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "source": "Yahoo Finance · ECOS · MOF · ECB · BIS · FRED",
                    "items": meta_items,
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
