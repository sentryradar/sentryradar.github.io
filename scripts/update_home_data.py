"""Fetch 62 global indices, commodities, FX, and sovereign rates + AI conferences."""

from __future__ import annotations

import csv
import io
import json
import math
import os
import re
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
INDICES_DIR = DATA_DIR / "indices"
INDICES_META_PATH = DATA_DIR / "indices_meta.json"
CONFERENCES_PATH = DATA_DIR / "conferences.json"

R2_NOT_FOUND_CODES = frozenset({"NoSuchKey", "404", "NotFound"})


def _build_r2_client() -> tuple[Any, str] | tuple[None, str]:
    """Create a Cloudflare R2 S3-compatible client when all R2_* env vars are set."""
    account_id = os.environ.get("R2_ACCOUNT_ID", "").strip()
    access_key = os.environ.get("R2_ACCESS_KEY_ID", "").strip()
    secret_key = os.environ.get("R2_SECRET_ACCESS_KEY", "").strip()
    bucket = os.environ.get("R2_BUCKET_NAME", "").strip()
    if not (account_id and access_key and secret_key and bucket):
        print("[R2] Env vars incomplete; running in local-only mode.", flush=True)
        return None, ""
    import boto3
    from botocore.config import Config

    client = boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
        config=Config(retries={"max_attempts": 3, "mode": "standard"}),
    )
    return client, bucket


def _r2_load_json(client: Any, bucket: str, key: str) -> dict[str, Any] | None:
    """Download and parse a JSON object from R2, returning None if absent."""
    from botocore.exceptions import ClientError

    try:
        resp = client.get_object(Bucket=bucket, Key=key)
        raw = resp["Body"].read().decode("utf-8")
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except ClientError as exc:
        code = str(exc.response.get("Error", {}).get("Code", ""))
        if code in R2_NOT_FOUND_CODES:
            return None
        print(f"[R2] WARN get_object({key}) failed ({code}): {exc}", flush=True)
        return None
    except Exception as exc:  # noqa: BLE001
        print(f"[R2] WARN get_object({key}) failed: {exc}", flush=True)
        return None


def _r2_head_exists(client: Any, bucket: str, key: str) -> bool:
    """Return True if an object already exists in R2."""
    from botocore.exceptions import ClientError

    try:
        client.head_object(Bucket=bucket, Key=key)
        return True
    except ClientError as exc:
        code = str(exc.response.get("Error", {}).get("Code", ""))
        if code in R2_NOT_FOUND_CODES:
            return False
        raise


def _r2_put_json(
    client: Any,
    bucket: str,
    key: str,
    payload: dict[str, Any],
    cache_control: str = "public, max-age=300",
    compact: bool = True,
) -> None:
    """Upload a JSON object to R2 with explicit content type and cache headers."""
    if compact:
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    else:
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    client.put_object(
        Bucket=bucket,
        Key=key,
        Body=text.encode("utf-8"),
        ContentType="application/json; charset=utf-8",
        CacheControl=cache_control,
    )

INDEX_SPECS: list[dict[str, Any]] = [
    # Equity (45, grouped by sector: 글로벌 / 아시아 / 오세아니아 / 미주 / 유럽)
    {"key": "GLOBAL_W1DOW", "category": "equity", "sector": "글로벌", "country": "", "name": "다우존스 글로벌", "symbol": "^W1DOW", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "free"},
    {"key": "KR_KOSPI", "category": "equity", "sector": "아시아", "country": "한국", "name": "코스피", "symbol": "^KS11", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "KR"},
    {"key": "KR_KOSDAQ", "category": "equity", "sector": "아시아", "country": "한국", "name": "코스닥", "symbol": "^KQ11", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "KR"},
    {"key": "JP_N225", "category": "equity", "sector": "아시아", "country": "일본", "name": "니케이 225", "symbol": "^N225", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "JP"},
    {"key": "CN_SSE", "category": "equity", "sector": "아시아", "country": "중국", "name": "상하이종합", "symbol": "000001.SS", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "CN"},
    {"key": "CN_SZSE", "category": "equity", "sector": "아시아", "country": "중국", "name": "선전성분", "symbol": "399001.SZ", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "CN"},
    {"key": "HK_HSI", "category": "equity", "sector": "아시아", "country": "홍콩", "name": "항셍", "symbol": "^HSI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "HK"},
    {"key": "TW_TWII", "category": "equity", "sector": "아시아", "country": "대만", "name": "가권", "symbol": "^TWII", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "TW"},
    {"key": "IN_NIFTY", "category": "equity", "sector": "아시아", "country": "인도", "name": "Nifty 50", "symbol": "^NSEI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "IN"},
    {"key": "SG_STI", "category": "equity", "sector": "아시아", "country": "싱가포르", "name": "STI", "symbol": "^STI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "SG"},
    {"key": "ID_IDX", "category": "equity", "sector": "아시아", "country": "인도네시아", "name": "IDX", "symbol": "^JKSE", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "ID"},
    {"key": "MY_KLCI", "category": "equity", "sector": "아시아", "country": "말레이시아", "name": "KLCI", "symbol": "^KLSE", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "MY"},
    {"key": "AU_ASX200", "category": "equity", "sector": "오세아니아", "country": "호주", "name": "ASX 200", "symbol": "^AXJO", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "AU"},
    {"key": "NZ_NZ50", "category": "equity", "sector": "오세아니아", "country": "뉴질랜드", "name": "NZX 50", "symbol": "^NZ50", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "NZ"},
    {"key": "US_SP500", "category": "equity", "sector": "미주", "country": "미국", "name": "S&P 500", "symbol": "^GSPC", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_NDX", "category": "equity", "sector": "미주", "country": "미국", "name": "나스닥 100", "symbol": "^NDX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_DOW", "category": "equity", "sector": "미주", "country": "미국", "name": "다우", "symbol": "^DJI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_RUT", "category": "equity", "sector": "미주", "country": "미국", "name": "러셀 2000", "symbol": "^RUT", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_SOX", "category": "equity", "sector": "미주", "country": "미국", "name": "필라델피아 반도체", "symbol": "^SOX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "US_VIX", "category": "equity", "sector": "미주", "country": "미국", "name": "VIX", "symbol": "^VIX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "CA_TSX", "category": "equity", "sector": "미주", "country": "캐나다", "name": "S&P/TSX", "symbol": "^GSPTSE", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "CA"},
    {"key": "MX_IPC", "category": "equity", "sector": "미주", "country": "멕시코", "name": "IPC", "symbol": "^MXX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "MX"},
    {"key": "BR_BVSP", "category": "equity", "sector": "미주", "country": "브라질", "name": "보베스파", "symbol": "^BVSP", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "BR"},
    {"key": "EU_STOXX50", "category": "equity", "sector": "유럽", "country": "", "name": "유로 Stoxx 50", "symbol": "^STOXX50E", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "EU"},
    {"key": "EU_STOXX600", "category": "equity", "sector": "유럽", "country": "", "name": "유로 Stoxx 600", "symbol": "^STOXX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "EU"},
    {"key": "DE_DAX", "category": "equity", "sector": "유럽", "country": "독일", "name": "DAX", "symbol": "^GDAXI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "DE"},
    {"key": "GB_FTSE", "category": "equity", "sector": "유럽", "country": "영국", "name": "FTSE 100", "symbol": "^FTSE", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "GB"},
    {"key": "FR_CAC40", "category": "equity", "sector": "유럽", "country": "프랑스", "name": "CAC 40", "symbol": "^FCHI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "FR"},
    {"key": "NL_AEX", "category": "equity", "sector": "유럽", "country": "네덜란드", "name": "AEX", "symbol": "^AEX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "NL"},
    {"key": "ES_IBEX", "category": "equity", "sector": "유럽", "country": "스페인", "name": "IBEX 35", "symbol": "^IBEX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "ES"},
    {"key": "IT_MIB", "category": "equity", "sector": "유럽", "country": "이탈리아", "name": "FTSE MIB", "symbol": "FTSEMIB.MI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "IT"},
    {"key": "CH_SMI", "category": "equity", "sector": "유럽", "country": "스위스", "name": "SMI", "symbol": "^SSMI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "CH"},
    {"key": "SE_OMX30", "category": "equity", "sector": "유럽", "country": "스웨덴", "name": "OMX 30", "symbol": "^OMX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "SE"},
    {"key": "NO_OBX", "category": "equity", "sector": "유럽", "country": "노르웨이", "name": "OBX", "symbol": "OBX.OL", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "NO"},
    {"key": "DK_OMXC25", "category": "equity", "sector": "유럽", "country": "덴마크", "name": "OMXC 25", "symbol": "^OMXC25", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "DK"},
    {"key": "FI_OMXH25", "category": "equity", "sector": "유럽", "country": "핀란드", "name": "OMXH 25", "symbol": "^OMXH25", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "FI"},
    {"key": "BE_BEL20", "category": "equity", "sector": "유럽", "country": "벨기에", "name": "BEL 20", "symbol": "^BFX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "BE"},
    {"key": "AT_ATX", "category": "equity", "sector": "유럽", "country": "오스트리아", "name": "ATX", "symbol": "^ATX", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "AT"},
    {"key": "IE_ISEQ", "category": "equity", "sector": "유럽", "country": "아일랜드", "name": "ISEQ", "symbol": "^ISEQ", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "IE"},
    {"key": "PT_PSI20", "category": "equity", "sector": "유럽", "country": "포르투갈", "name": "PSI 20", "symbol": "PSI20.LS", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "PT"},
    {"key": "GR_GD", "category": "equity", "sector": "유럽", "country": "그리스", "name": "ASE", "symbol": "GD.AT", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "GR"},
    {"key": "TR_BIST100", "category": "equity", "sector": "유럽", "country": "튀르키예", "name": "BIST 100", "symbol": "XU100.IS", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "TR"},
    {"key": "LT_OMXVGI", "category": "equity", "sector": "유럽", "country": "리투아니아", "name": "OMX Vilnius", "symbol": "^OMXVGI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "LT"},
    {"key": "EE_OMXTGI", "category": "equity", "sector": "유럽", "country": "에스토니아", "name": "OMX Tallinn", "symbol": "^OMXTGI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "EE"},
    {"key": "LV_OMXRGI", "category": "equity", "sector": "유럽", "country": "라트비아", "name": "OMX Riga", "symbol": "^OMXRGI", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "LV"},

    # Commodity (23, grouped by sector: 광물 / 에너지 / 농축산물, free-rotating globe)
    {"key": "CMD_GOLD", "category": "commodity", "sector": "광물", "country": "원자재", "name": "금", "symbol": "GC=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/oz", "globeMode": "free"},
    {"key": "CMD_SILVER", "category": "commodity", "sector": "광물", "country": "원자재", "name": "은", "symbol": "SI=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/oz", "globeMode": "free"},
    {"key": "CMD_COPPER", "category": "commodity", "sector": "광물", "country": "원자재", "name": "구리", "symbol": "HG=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/lb", "globeMode": "free"},
    {"key": "CMD_PLATINUM", "category": "commodity", "sector": "광물", "country": "원자재", "name": "백금", "symbol": "PL=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/oz", "globeMode": "free"},
    {"key": "CMD_PALLADIUM", "category": "commodity", "sector": "광물", "country": "원자재", "name": "팔라듐", "symbol": "PA=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/oz", "globeMode": "free"},
    {"key": "CMD_ALUMINUM", "category": "commodity", "sector": "광물", "country": "원자재", "name": "알루미늄", "symbol": "ALI=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/t", "globeMode": "free"},
    {"key": "CMD_WTI", "category": "commodity", "sector": "에너지", "country": "원자재", "name": "WTI", "symbol": "CL=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/bbl", "globeMode": "free"},
    {"key": "CMD_BRENT", "category": "commodity", "sector": "에너지", "country": "원자재", "name": "브렌트유", "symbol": "BZ=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/bbl", "globeMode": "free"},
    {"key": "CMD_NATGAS", "category": "commodity", "sector": "에너지", "country": "원자재", "name": "천연가스", "symbol": "NG=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/MMBtu", "globeMode": "free"},
    {"key": "CMD_HEATINGOIL", "category": "commodity", "sector": "에너지", "country": "원자재", "name": "난방유", "symbol": "HO=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/gal", "globeMode": "free"},
    {"key": "CMD_GASOLINE", "category": "commodity", "sector": "에너지", "country": "원자재", "name": "가솔린", "symbol": "RB=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/gal", "globeMode": "free"},
    {"key": "CMD_WHEAT", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "밀", "symbol": "ZW=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/bu", "globeMode": "free"},
    {"key": "CMD_CORN", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "옥수수", "symbol": "ZC=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/bu", "globeMode": "free"},
    {"key": "CMD_SOYBEAN", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "대두", "symbol": "ZS=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/bu", "globeMode": "free"},
    {"key": "CMD_SOYOIL", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "대두유", "symbol": "ZL=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/lb", "globeMode": "free"},
    {"key": "CMD_SOYMEAL", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "대두박", "symbol": "ZM=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/st", "globeMode": "free"},
    {"key": "CMD_COFFEE", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "커피", "symbol": "KC=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/lb", "globeMode": "free"},
    {"key": "CMD_SUGAR", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "설탕", "symbol": "SB=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/lb", "globeMode": "free"},
    {"key": "CMD_COTTON", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "면화", "symbol": "CT=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/lb", "globeMode": "free"},
    {"key": "CMD_COCOA", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "코코아", "symbol": "CC=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/t", "globeMode": "free"},
    {"key": "CMD_CATTLE", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "생우", "symbol": "LE=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/lb", "globeMode": "free"},
    {"key": "CMD_FEEDER", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "비육우", "symbol": "GF=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/lb", "globeMode": "free"},
    {"key": "CMD_HOGS", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "돈육", "symbol": "HE=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/lb", "globeMode": "free"},
    {"key": "CMD_OATS", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "귀리", "symbol": "ZO=F", "source": "yahoo", "chartType": "candlestick", "unit": "US¢/bu", "globeMode": "free"},
    {"key": "CMD_RICE", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "쌀", "symbol": "ZR=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/cwt", "globeMode": "free"},
    {"key": "CMD_LUMBER", "category": "commodity", "sector": "농축산물", "country": "원자재", "name": "목재", "symbol": "LBR=F", "source": "yahoo", "chartType": "candlestick", "unit": "USD/1k bf", "globeMode": "free"},

    # FX (49 total: 6 달러 관련 + 43 한국 원 관련; non-Yahoo KRW pairs via official BOK ECOS 731Y001/D/*)
    # 달러 관련 (6)
    {"key": "FX_DXY", "category": "fx", "sector": "달러 관련", "country": "글로벌", "name": "달러 인덱스", "symbol": "DX-Y.NYB", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "country", "globeCode": "US"},
    {"key": "FX_KRWUSD", "category": "fx", "sector": "달러 관련", "country": "환율", "name": "1000원/달러", "symbol": "KRWUSD=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "scale": 1000, "globeMode": "pair", "globePair": ["KR", "US"]},
    {"key": "FX_USDJPY", "category": "fx", "sector": "달러 관련", "country": "환율", "name": "100엔/달러", "symbol": "JPY=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "scale": 100, "invert": True, "globeMode": "pair", "globePair": ["JP", "US"]},
    {"key": "FX_USDCNY", "category": "fx", "sector": "달러 관련", "country": "환율", "name": "위안/달러", "symbol": "CNY=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "invert": True, "globeMode": "pair", "globePair": ["CN", "US"]},
    {"key": "FX_EURUSD", "category": "fx", "sector": "달러 관련", "country": "환율", "name": "유로/달러", "symbol": "EURUSD=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["EU", "US"]},
    {"key": "FX_GBPUSD", "category": "fx", "sector": "달러 관련", "country": "환율", "name": "파운드/달러", "symbol": "GBPUSD=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["GB", "US"]},
    # 한국 원 관련 (43): 주요(5) -> 핵심 교역·금융 -> 아시아·신흥·중동 -> 유럽·에너지·신흥 -> 기타 지역
    {"key": "FX_USDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "달러/원", "symbol": "KRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["US", "KR"]},
    {"key": "FX_JPYKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "엔/원", "symbol": "JPYKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["JP", "KR"]},
    {"key": "FX_CNYKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "위안/원", "symbol": "731Y001/D/0000053", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["CN", "KR"]},
    {"key": "FX_EURKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "유로/원", "symbol": "EURKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["EU", "KR"]},
    {"key": "FX_GBPKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "파운드/원", "symbol": "GBPKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["GB", "KR"]},
    {"key": "FX_AUDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "호주 달러/원", "symbol": "AUDKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["AU", "KR"]},
    {"key": "FX_CADKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "캐나다 달러/원", "symbol": "CADKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["CA", "KR"]},
    {"key": "FX_CHFKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "스위스 프랑/원", "symbol": "CHFKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["CH", "KR"]},
    {"key": "FX_HKDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "홍콩 달러/원", "symbol": "HKDKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["HK", "KR"]},
    {"key": "FX_TWDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "대만 달러/원", "symbol": "TWDKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["TW", "KR"]},
    {"key": "FX_SGDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "싱가포르 달러/원", "symbol": "SGDKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["SG", "KR"]},
    {"key": "FX_VNDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "베트남 100동/원", "symbol": "731Y001/D/0000035", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["VN", "KR"]},
    {"key": "FX_NZDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "뉴질랜드 달러/원", "symbol": "NZDKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["NZ", "KR"]},
    {"key": "FX_THBKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "태국 바트/원", "symbol": "THBKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["TH", "KR"]},
    {"key": "FX_INRKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "인도 루피/원", "symbol": "INRKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["IN", "KR"]},
    {"key": "FX_IDRKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "인도네시아 100루피아/원", "symbol": "IDRKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "scale": 100, "scale_if_below": 1.0, "globeMode": "pair", "globePair": ["ID", "KR"]},
    {"key": "FX_MYRKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "말레이시아 링깃/원", "symbol": "MYRKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["MY", "KR"]},
    {"key": "FX_PHPKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "필리핀 페소/원", "symbol": "731Y001/D/0000034", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["PH", "KR"]},
    {"key": "FX_MXNKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "멕시코 페소/원", "symbol": "731Y001/D/0000040", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["MX", "KR"]},
    {"key": "FX_BRLKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "브라질 헤알/원", "symbol": "731Y001/D/0000041", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["BR", "KR"]},
    {"key": "FX_AEDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "UAE 디르함/원", "symbol": "731Y001/D/0000023", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["AE", "KR"]},
    {"key": "FX_SARKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "사우디 리얄/원", "symbol": "731Y001/D/0000020", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["SA", "KR"]},
    {"key": "FX_PLNKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "폴란드 즈워티/원", "symbol": "731Y001/D/0000045", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["PL", "KR"]},
    {"key": "FX_SEKKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "스웨덴 크로나/원", "symbol": "731Y001/D/0000016", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["SE", "KR"]},
    {"key": "FX_NOKKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "노르웨이 크로네/원", "symbol": "731Y001/D/0000019", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["NO", "KR"]},
    {"key": "FX_DKKKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "덴마크 크로네/원", "symbol": "731Y001/D/0000018", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["DK", "KR"]},
    {"key": "FX_CZKKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "체코 코루나/원", "symbol": "731Y001/D/0000046", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["CZ", "KR"]},
    {"key": "FX_HUFKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "헝가리 포린트/원", "symbol": "731Y001/D/0000044", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["HU", "KR"]},
    {"key": "FX_TRYKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "튀르키예 리라/원", "symbol": "731Y001/D/0000050", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["TR", "KR"]},
    {"key": "FX_QARKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "카타르 리얄/원", "symbol": "731Y001/D/0000047", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["QA", "KR"]},
    {"key": "FX_KWDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "쿠웨이트 디나르/원", "symbol": "731Y001/D/0000021", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["KW", "KR"]},
    {"key": "FX_ILSKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "이스라엘 셰켈/원", "symbol": "731Y001/D/0000048", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["IL", "KR"]},
    {"key": "FX_ZARKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "남아공 랜드/원", "symbol": "ZARKRW=X", "source": "yahoo", "chartType": "candlestick", "unit": "", "globeMode": "pair", "globePair": ["ZA", "KR"]},
    {"key": "FX_RUBKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "러시아 루블/원", "symbol": "731Y001/D/0000043", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["RU", "KR"]},
    {"key": "FX_ARSKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "아르헨티나 페소/원", "symbol": "731Y001/D/0000042", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["AR", "KR"]},
    {"key": "FX_EGPKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "이집트 파운드/원", "symbol": "731Y001/D/0000052", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["EG", "KR"]},
    {"key": "FX_BHDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "바레인 디나르/원", "symbol": "731Y001/D/0000022", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["BH", "KR"]},
    {"key": "FX_JODKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "요르단 디나르/원", "symbol": "731Y001/D/0000049", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["JO", "KR"]},
    {"key": "FX_KZTKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "카자흐스탄 텡게/원", "symbol": "731Y001/D/0000033", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["KZ", "KR"]},
    {"key": "FX_MNTKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "몽골 투그릭/원", "symbol": "731Y001/D/0000032", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["MN", "KR"]},
    {"key": "FX_BNDKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "브루나이 달러/원", "symbol": "731Y001/D/0000036", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["BN", "KR"]},
    {"key": "FX_PKRKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "파키스탄 루피/원", "symbol": "731Y001/D/0000038", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["PK", "KR"]},
    {"key": "FX_BDTKRW", "category": "fx", "sector": "한국 원 관련", "country": "환율", "name": "방글라데시 타카/원", "symbol": "731Y001/D/0000039", "source": "ecos", "chartType": "area", "unit": "", "globeMode": "pair", "globePair": ["BD", "KR"]},

    # Policy Rates (32 countries: KR via BOK ECOS with BIS fallback, 31 via BIS, 5 sectors: 아시아 / 오세아니아 / 북미 / 유럽 / 남미)
    {"key": "POLICY_KR", "category": "policy", "sector": "아시아", "country": "한국", "name": "", "symbol": "722Y001/D/0101000", "source": "ecos", "fallbackSource": "bis", "fallbackSymbol": "KR", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "POLICY_JP", "category": "policy", "sector": "아시아", "country": "일본", "name": "", "symbol": "JP", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "POLICY_CN", "category": "policy", "sector": "아시아", "country": "중국", "name": "", "symbol": "CN", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "CN"},
    {"key": "POLICY_IN", "category": "policy", "sector": "아시아", "country": "인도", "name": "", "symbol": "IN", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "IN"},
    {"key": "POLICY_HK", "category": "policy", "sector": "아시아", "country": "홍콩", "name": "", "symbol": "HK", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "HK"},
    {"key": "POLICY_ID", "category": "policy", "sector": "아시아", "country": "인도네시아", "name": "", "symbol": "ID", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "ID"},
    {"key": "POLICY_MY", "category": "policy", "sector": "아시아", "country": "말레이시아", "name": "", "symbol": "MY", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "MY"},
    {"key": "POLICY_TH", "category": "policy", "sector": "아시아", "country": "태국", "name": "", "symbol": "TH", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "TH"},
    {"key": "POLICY_PH", "category": "policy", "sector": "아시아", "country": "필리핀", "name": "", "symbol": "PH", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "PH"},
    {"key": "POLICY_AU", "category": "policy", "sector": "오세아니아", "country": "호주", "name": "", "symbol": "AU", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "AU"},
    {"key": "POLICY_NZ", "category": "policy", "sector": "오세아니아", "country": "뉴질랜드", "name": "", "symbol": "NZ", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "NZ"},
    {"key": "POLICY_US", "category": "policy", "sector": "북미", "country": "미국", "name": "", "symbol": "US", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "POLICY_CA", "category": "policy", "sector": "북미", "country": "캐나다", "name": "", "symbol": "CA", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "CA"},
    {"key": "POLICY_MX", "category": "policy", "sector": "북미", "country": "멕시코", "name": "", "symbol": "MX", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "MX"},
    {"key": "POLICY_EU", "category": "policy", "sector": "유럽", "country": "유로존", "name": "", "symbol": "XM", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "POLICY_GB", "category": "policy", "sector": "유럽", "country": "영국", "name": "", "symbol": "GB", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "GB"},
    {"key": "POLICY_CH", "category": "policy", "sector": "유럽", "country": "스위스", "name": "", "symbol": "CH", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "CH"},
    {"key": "POLICY_SE", "category": "policy", "sector": "유럽", "country": "스웨덴", "name": "", "symbol": "SE", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "SE"},
    {"key": "POLICY_NO", "category": "policy", "sector": "유럽", "country": "노르웨이", "name": "", "symbol": "NO", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "NO"},
    {"key": "POLICY_DK", "category": "policy", "sector": "유럽", "country": "덴마크", "name": "", "symbol": "DK", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "DK"},
    {"key": "POLICY_PL", "category": "policy", "sector": "유럽", "country": "폴란드", "name": "", "symbol": "PL", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "PL"},
    {"key": "POLICY_CZ", "category": "policy", "sector": "유럽", "country": "체코", "name": "", "symbol": "CZ", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "CZ"},
    {"key": "POLICY_HU", "category": "policy", "sector": "유럽", "country": "헝가리", "name": "", "symbol": "HU", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "HU"},
    {"key": "POLICY_RO", "category": "policy", "sector": "유럽", "country": "루마니아", "name": "", "symbol": "RO", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "RO"},
    {"key": "POLICY_IS", "category": "policy", "sector": "유럽", "country": "아이슬란드", "name": "", "symbol": "IS", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "IS"},
    {"key": "POLICY_RS", "category": "policy", "sector": "유럽", "country": "세르비아", "name": "", "symbol": "RS", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "RS"},
    {"key": "POLICY_TR", "category": "policy", "sector": "유럽", "country": "튀르키예", "name": "", "symbol": "TR", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "TR"},
    {"key": "POLICY_RU", "category": "policy", "sector": "유럽", "country": "러시아", "name": "", "symbol": "RU", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "RU"},
    {"key": "POLICY_BR", "category": "policy", "sector": "남미", "country": "브라질", "name": "", "symbol": "BR", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "BR"},
    {"key": "POLICY_CL", "category": "policy", "sector": "남미", "country": "칠레", "name": "", "symbol": "CL", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "CL"},
    {"key": "POLICY_CO", "category": "policy", "sector": "남미", "country": "콜롬비아", "name": "", "symbol": "CO", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "CO"},
    {"key": "POLICY_PE", "category": "policy", "sector": "남미", "country": "페루", "name": "", "symbol": "PE", "source": "bis", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "PE"},

    # Sovereign Bond Yields (20, grouped by country: 3/5/10/20/30 or 2/5/10/20/30)
    {"key": "RATE_KR3Y", "category": "bond", "sector": "한국", "country": "한국", "name": "3년물", "symbol": "817Y002/D/010200000", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_KR5Y", "category": "bond", "sector": "한국", "country": "한국", "name": "5년물", "symbol": "817Y002/D/010200001", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_KR10Y", "category": "bond", "sector": "한국", "country": "한국", "name": "10년물", "symbol": "817Y002/D/010210000", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_KR20Y", "category": "bond", "sector": "한국", "country": "한국", "name": "20년물", "symbol": "817Y002/D/010220000", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_KR30Y", "category": "bond", "sector": "한국", "country": "한국", "name": "30년물", "symbol": "817Y002/D/010230000", "source": "ecos", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "KR"},
    {"key": "RATE_US3Y", "category": "bond", "sector": "미국", "country": "미국", "name": "3년물", "symbol": "DGS3", "source": "fred", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_US5Y", "category": "bond", "sector": "미국", "country": "미국", "name": "5년물", "symbol": "^FVX", "source": "yahoo", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_US10Y", "category": "bond", "sector": "미국", "country": "미국", "name": "10년물", "symbol": "^TNX", "source": "yahoo", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_US20Y", "category": "bond", "sector": "미국", "country": "미국", "name": "20년물", "symbol": "DGS20", "source": "fred", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_US30Y", "category": "bond", "sector": "미국", "country": "미국", "name": "30년물", "symbol": "^TYX", "source": "yahoo", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "US"},
    {"key": "RATE_JP2Y", "category": "bond", "sector": "일본", "country": "일본", "name": "2년물", "symbol": "2Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_JP5Y", "category": "bond", "sector": "일본", "country": "일본", "name": "5년물", "symbol": "5Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_JP10Y", "category": "bond", "sector": "일본", "country": "일본", "name": "10년물", "symbol": "10Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_JP20Y", "category": "bond", "sector": "일본", "country": "일본", "name": "20년물", "symbol": "20Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_JP30Y", "category": "bond", "sector": "일본", "country": "일본", "name": "30년물", "symbol": "30Y", "source": "mof", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "JP"},
    {"key": "RATE_EU2Y", "category": "bond", "sector": "유로존", "country": "유로존", "name": "2년물", "symbol": "SR_2Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "RATE_EU5Y", "category": "bond", "sector": "유로존", "country": "유로존", "name": "5년물", "symbol": "SR_5Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "RATE_EU10Y", "category": "bond", "sector": "유로존", "country": "유로존", "name": "10년물", "symbol": "SR_10Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "RATE_EU20Y", "category": "bond", "sector": "유로존", "country": "유로존", "name": "20년물", "symbol": "SR_20Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
    {"key": "RATE_EU30Y", "category": "bond", "sector": "유로존", "country": "유로존", "name": "30년물", "symbol": "SR_30Y", "source": "ecb", "chartType": "area", "unit": "%", "globeMode": "country", "globeCode": "EU"},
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
    """Fetch HTTP text with UTF-8 to cp932 fallback and 1 transient retry."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; SentryRadarBot/1.0)",
            "Accept": "application/json, text/plain, */*",
        },
    )
    attempts = 1 if "stats.bis.org" in url else 2
    last_exc: Exception | None = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw: bytes = resp.read()
            try:
                return raw.decode("utf-8")
            except UnicodeDecodeError:
                return raw.decode("cp932", errors="replace")
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if attempt + 1 < attempts and exc.code in (429, 500, 502, 503, 504):
                time.sleep(2.0)
                continue
            raise
        except urllib.error.URLError as exc:
            last_exc = exc
            if attempt + 1 < attempts:
                time.sleep(2.0)
                continue
            raise
    if last_exc is not None:
        raise last_exc
    raise RuntimeError(f"Failed to fetch {url}")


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
    if spec.get("symbol") in ("EURUSD=X", "GBPUSD=X", "KRWUSD=X", "JPY=X", "CNY=X"):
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

    scale = float(spec.get("scale", 1.0))
    scale_if_below = spec.get("scale_if_below")
    invert = bool(spec.get("invert", False))
    dedup_bars: dict[str, dict[str, Any]] = {}
    for ts, o_val, h_val, l_val, c_val in zip(timestamps, opens, highs, lows, closes):
        if c_val is None:
            continue
        dt_str = datetime.fromtimestamp(int(ts), tz=tz).strftime("%Y-%m-%d")
        if invert:
            c_raw = float(c_val)
            if c_raw <= 0.0:
                continue
            o_raw = float(o_val) if o_val is not None and float(o_val) > 0.0 else c_raw
            h_raw = float(h_val) if h_val is not None and float(h_val) > 0.0 else c_raw
            l_raw = float(l_val) if l_val is not None and float(l_val) > 0.0 else c_raw
            c_f = scale / c_raw
            o_f = scale / o_raw
            h_cand = scale / l_raw
            l_cand = scale / h_raw
            h_f = max(o_f, h_cand, l_cand, c_f)
            l_f = min(o_f, h_cand, l_cand, c_f)
        else:
            allow_non_pos = spec.get("key") == "CMD_WTI" and dt_str.startswith("2020-04")
            c_raw = float(c_val)
            if c_raw <= 0.0 and not allow_non_pos:
                continue
            eff_scale = (
                scale
                if (scale_if_below is None or c_raw < float(scale_if_below))
                else 1.0
            )
            o_raw = float(o_val) if o_val is not None and (allow_non_pos or float(o_val) > 0.0) else c_raw
            h_raw_in = float(h_val) if h_val is not None and (allow_non_pos or float(h_val) > 0.0) else c_raw
            l_raw_in = float(l_val) if l_val is not None and (allow_non_pos or float(l_val) > 0.0) else c_raw
            c_f = c_raw * eff_scale
            o_f = o_raw * eff_scale
            h_raw = h_raw_in * eff_scale
            l_raw = l_raw_in * eff_scale
            h_f = max(o_f, h_raw, l_raw, c_f)
            l_f = min(o_f, h_raw, l_raw, c_f)
        dedup_bars[dt_str] = {
            "time": dt_str,
            "open": _round_val(o_f, spec),
            "high": _round_val(h_f, spec),
            "low": _round_val(l_f, spec),
            "close": _round_val(c_f, spec),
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
    by_tenor: dict[str, dict[str, float]] = {"2Y": {}, "5Y": {}, "10Y": {}, "20Y": {}, "30Y": {}}
    for url in urls:
        try:
            text = fetch_text(url, timeout=20)
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] MOF fetch failed for {url}: {exc}")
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
                        if name in ("2Y", "5Y", "10Y", "20Y", "30Y"):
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
    """Return daily and weekly bars (last 10 years, matching ECB/FRED/ECOS) for a Japan MOF JGB tenor."""
    cache = _load_mof_cache()
    cutoff = (datetime.now(timezone.utc) - timedelta(days=3650)).strftime("%Y-%m-%d")
    pts = [(dt, val) for dt, val in cache.get(str(spec["symbol"]), []) if dt >= cutoff]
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
    """Fetch official rate/yield observations from FRED API or public CSV fallback."""
    fred_key = os.getenv("FRED_API_KEY", "").strip()
    series_id = urllib.parse.quote(str(spec["symbol"]), safe="")
    obs_start = (datetime.now(timezone.utc) - timedelta(days=3650)).strftime("%Y-%m-%d")
    points: list[tuple[str, float]] = []
    if fred_key:
        url = (
            f"https://api.stlouisfed.org/fred/series/observations"
            f"?series_id={series_id}&api_key={fred_key}&file_type=json"
            f"&observation_start={obs_start}&sort_order=asc"
        )
        payload = json.loads(fetch_text(url, timeout=20))
        for obs in payload.get("observations", []):
            dt_str = str(obs.get("date", "")).strip()
            val_str = str(obs.get("value", "")).strip()
            if not dt_str or not val_str or val_str == ".":
                continue
            try:
                points.append((dt_str[:10], float(val_str)))
            except ValueError:
                continue
    else:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={obs_start}"
        text = fetch_text(url, timeout=20)
        for row in csv.reader(io.StringIO(text)):
            if len(row) < 2 or row[0].upper() in ("DATE", "OBSERVATION_DATE"):
                continue
            dt_str = row[0].strip()
            val_str = row[1].strip()
            if not dt_str or not val_str or val_str == ".":
                continue
            try:
                points.append((dt_str[:10], float(val_str)))
            except ValueError:
                continue
    return _series_to_bars(points, spec)


_BIS_CACHE: dict[str, list[tuple[str, float]]] = {}
_BIS_FAILED: bool = False


def _load_bis_bulk_zip(start_period: str) -> dict[str, dict[str, float]]:
    """Download and parse the official BIS WS_CBPOL bulk daily CSV ZIP."""
    url = "https://data.bis.org/static/bulk/WS_CBPOL_csv_col.zip"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; SentryRadarBot/1.0)",
            "Accept": "application/zip, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw: bytes = resp.read()
    grouped: dict[str, dict[str, float]] = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            raise ValueError("No CSV found inside BIS bulk ZIP")
        with zf.open(csv_names[0]) as fh:
            reader = csv.reader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"))
            header = next(reader, [])
            freq_idx = header.index("FREQ") if "FREQ" in header else 0
            area_idx = header.index("REF_AREA") if "REF_AREA" in header else 2
            date_cols = [
                (idx, col)
                for idx, col in enumerate(header)
                if len(col) == 10 and col[4] == "-" and col[7] == "-" and col >= start_period
            ]
            for row in reader:
                if len(row) <= max(freq_idx, area_idx):
                    continue
                if row[freq_idx].strip().split(":")[0] != "D":
                    continue
                area = row[area_idx].strip().split(":")[0]
                if not area:
                    continue
                area_map = grouped.setdefault(area, {})
                for idx, dt_str in date_cols:
                    if idx >= len(row):
                        continue
                    val_str = row[idx].strip()
                    if not val_str:
                        continue
                    try:
                        val = float(val_str)
                        if math.isfinite(val):
                            area_map[dt_str] = val
                    except ValueError:
                        continue
    return grouped


def _fetch_bis_policy_series(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch official central bank daily policy rates from BIS SDMX API or bulk ZIP."""
    global _BIS_FAILED  # noqa: PLW0603
    if _BIS_FAILED:
        raise RuntimeError("BIS API unavailable")
    if not _BIS_CACHE:
        start_period = (datetime.now(timezone.utc) - timedelta(days=3650)).strftime("%Y-%m-%d")
        url = (
            f"https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/"
            f"D.KR+JP+CN+IN+HK+ID+MY+TH+PH+AU+NZ+US+CA+MX+XM+GB+CH+SE+NO+DK+PL+CZ+HU+RO+IS+RS+TR+RU+BR+CL+CO+PE"
            f"?startPeriod={start_period}&format=csv"
        )
        grouped: dict[str, dict[str, float]] = {}
        try:
            text = fetch_text(url, timeout=25)
            reader = csv.DictReader(io.StringIO(text))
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
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] BIS SDMX API failed ({exc}); falling back to official bulk ZIP")
            try:
                grouped = _load_bis_bulk_zip(start_period)
            except Exception:
                _BIS_FAILED = True
                raise
        for area, mp in grouped.items():
            _BIS_CACHE[area] = sorted(mp.items(), key=lambda x: x[0])

    pts = _BIS_CACHE.get(str(spec["symbol"]), [])
    return _series_to_bars(pts, spec)


def _extend_policy_series(
    daily_bars: list[dict[str, Any]],
    weekly_bars: list[dict[str, Any]],
    spec: dict[str, Any],
    max_business_days: int = 10,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Forward-fill flat policy rate bars up to max_business_days to latest weekday."""
    if spec.get("category") != "policy" or not daily_bars:
        return daily_bars, weekly_bars
    latest_weekday = datetime.now(timezone.utc).date()
    while latest_weekday.weekday() >= 5:
        latest_weekday -= timedelta(days=1)
    last_bar = daily_bars[-1]
    last_d = date.fromisoformat(str(last_bar["time"]))
    if last_d >= latest_weekday:
        return daily_bars, weekly_bars
    weekdays: list[date] = []
    cur = last_d + timedelta(days=1)
    while cur <= latest_weekday:
        if cur.weekday() < 5:
            weekdays.append(cur)
        cur += timedelta(days=1)
    if not weekdays or len(weekdays) > max_business_days:
        return daily_bars, weekly_bars
    val = float(last_bar["close"])
    extended_daily = list(daily_bars)
    for d in weekdays:
        dt_str = d.isoformat()
        extended_daily.append(
            {"time": dt_str, "open": val, "high": val, "low": val, "close": val}
        )
    extended_daily = extended_daily[-265:]
    extended_weekly = list(weekly_bars)
    end_bar = extended_daily[-1]
    if not extended_weekly or str(end_bar["time"]) > str(extended_weekly[-1]["time"]):
        extended_weekly.append(dict(end_bar))
    return extended_daily, extended_weekly


def fetch_symbol_dataset(spec: dict[str, Any]) -> dict[str, Any]:
    """Fetch daily, 10y weekly, and max monthly bars from Yahoo, ECOS, MOF, ECB, FRED, or BIS."""
    source = spec.get("source", "yahoo")
    monthly_bars: list[dict[str, Any]] = []
    if source == "yahoo":
        daily_bars = sanitize_ohlc_bars(_parse_chart_bars(spec, "1y", "1d")[-265:], spec)
        if len(daily_bars) < 2:
            time.sleep(2.0)
            daily_bars = sanitize_ohlc_bars(_parse_chart_bars(spec, "1y", "1d")[-265:], spec)
        weekly_bars = sanitize_ohlc_bars(_parse_chart_bars(spec, "10y", "1wk"), spec)
        monthly_bars = sanitize_ohlc_bars(_parse_chart_bars(spec, "max", "1mo"), spec)
    elif source == "ecos":
        try:
            daily_bars, weekly_bars = _fetch_ecos_series(spec)
            if len(daily_bars) < 2:
                raise ValueError(f"Insufficient ECOS daily bars for {spec['symbol']}")
        except Exception as exc:  # noqa: BLE001
            if spec.get("fallbackSource") == "bis":
                print(f"[WARN] ECOS fetch failed for {spec['key']} ({exc}); falling back to BIS")
                fb_spec = dict(spec)
                fb_spec["source"] = "bis"
                fb_spec["symbol"] = spec.get("fallbackSymbol", spec["symbol"])
                daily_bars, weekly_bars = _fetch_bis_policy_series(fb_spec)
            else:
                raise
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

    if spec.get("category") == "policy":
        daily_bars, weekly_bars = _extend_policy_series(
            daily_bars, weekly_bars, spec, max_business_days=10
        )
        monthly_bars = weekly_bars

    if len(daily_bars) < 2:
        raise ValueError(f"Insufficient daily bars for {spec['symbol']}")

    last_bar = daily_bars[-1]
    prev_bar = daily_bars[-2]
    change = _round_val(last_bar["close"] - prev_bar["close"], spec)
    change_pct = round((change / prev_bar["close"]) * 100.0, 2) if prev_bar["close"] else 0.0

    return {
        "key": spec["key"],
        "category": spec["category"],
        "sector": spec.get("sector", ""),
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


def _merge_bar_series(
    prev_bars: list[dict[str, Any]],
    new_bars: list[dict[str, Any]],
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Merge historical and freshly fetched OHLC bars by ISO date, preferring new values."""
    merged: dict[str, dict[str, Any]] = {}
    for bar in prev_bars:
        if isinstance(bar, dict):
            dt_key = bar.get("time")
            if isinstance(dt_key, str) and dt_key:
                merged[dt_key] = dict(bar)
    for bar in new_bars:
        if isinstance(bar, dict):
            dt_key = bar.get("time")
            if isinstance(dt_key, str) and dt_key:
                merged[dt_key] = dict(bar)
    ordered = [merged[k] for k in sorted(merged.keys())]
    if limit is not None:
        return ordered[-limit:]
    return ordered


def _replace_or_prepend_series(
    prev_bars: list[dict[str, Any]],
    new_bars: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Keep pre-window historical bars while replacing intra-window bars with fresh Yahoo series."""
    if len(new_bars) < 10:
        return _merge_bar_series(prev_bars, new_bars)
    first_new_time = str(new_bars[0].get("time", ""))
    older_bars = [
        bar
        for bar in prev_bars
        if isinstance(bar, dict) and bar.get("time") and str(bar["time"]) < first_new_time
    ]
    return _merge_bar_series(older_bars, new_bars)


def _merge_with_previous_dataset(
    dataset: dict[str, Any],
    prev_dataset: dict[str, Any] | None,
    spec: dict[str, Any],
) -> dict[str, Any]:
    """Preserve previously valid historical bars temporarily omitted by upstream APIs."""
    if not isinstance(prev_dataset, dict) or not prev_dataset:
        return dataset

    # Discard unscaled/uninverted historical series when a spec switches unit scale or inversion.
    if float(spec.get("scale", 1.0)) != 1.0 or bool(spec.get("invert", False)):
        prev_last = prev_dataset.get("last_close")
        new_last = dataset.get("last_close")
        if isinstance(new_last, (int, float)) and new_last > 0:
            if isinstance(prev_last, (int, float)) and prev_last > 0:
                ratio = new_last / prev_last
                if ratio > 10.0 or ratio < 0.1:
                    print(
                        f"[SCALE] Resetting {spec['key']} history ({prev_last} -> {new_last})",
                        flush=True,
                    )
                    return dataset
            for series_key in ("monthly_bars", "weekly_bars"):
                prev_series = prev_dataset.get(series_key)
                if not isinstance(prev_series, list):
                    continue
                for bar in prev_series:
                    val = bar.get("close") if isinstance(bar, dict) else None
                    if isinstance(val, (int, float)) and val > 0:
                        if val > new_last * 10.0 or val < new_last * 0.1:
                            print(
                                f"[SCALE] Resetting {spec['key']} history (prev bar anomaly {val} vs {new_last})",
                                flush=True,
                            )
                            return dataset

    prev_daily = prev_dataset.get("daily_bars")
    prev_weekly = prev_dataset.get("weekly_bars")
    prev_monthly = prev_dataset.get("monthly_bars")

    merged_daily = _merge_bar_series(
        prev_daily if isinstance(prev_daily, list) else [],
        dataset.get("daily_bars", []),
        limit=265,
    )
    merged_daily = sanitize_ohlc_bars(merged_daily, spec)
    if spec.get("source", "yahoo") == "yahoo":
        merged_weekly = _replace_or_prepend_series(
            prev_weekly if isinstance(prev_weekly, list) else [],
            dataset.get("weekly_bars", []),
        )
        merged_monthly = _replace_or_prepend_series(
            prev_monthly if isinstance(prev_monthly, list) else [],
            dataset.get("monthly_bars", []),
        )
    else:
        merged_weekly = _merge_bar_series(
            prev_weekly if isinstance(prev_weekly, list) else [],
            dataset.get("weekly_bars", []),
        )
        merged_monthly = _merge_bar_series(
            prev_monthly if isinstance(prev_monthly, list) else [],
            dataset.get("monthly_bars", []),
        )

    merged_weekly = sanitize_ohlc_bars(merged_weekly, spec)
    merged_monthly = sanitize_ohlc_bars(merged_monthly, spec)

    updated = dict(dataset)
    updated["daily_bars"] = merged_daily
    updated["weekly_bars"] = merged_weekly
    updated["monthly_bars"] = merged_monthly

    if len(merged_daily) >= 2:
        last_bar = merged_daily[-1]
        prev_bar = merged_daily[-2]
        change = _round_val(float(last_bar["close"]) - float(prev_bar["close"]), spec)
        prev_close = float(prev_bar["close"])
        change_pct = round((change / prev_close) * 100.0, 2) if prev_close else 0.0
        updated["last_date"] = last_bar["time"]
        updated["last_close"] = last_bar["close"]
        updated["prev_close"] = prev_bar["close"]
        updated["change"] = change
        updated["change_pct"] = change_pct

    return updated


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

    r2_client, r2_bucket = _build_r2_client()
    r2_uploaded = 0
    r2_uploaded_keys: set[str] = set()

    prev_meta = (
        _r2_load_json(r2_client, r2_bucket, "home/indices_meta.json")
        if r2_client
        else None
    )
    if prev_meta is None:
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
        r2_key = f"home/indices/{key}.json"
        try:
            dataset = fetch_symbol_dataset(spec)
            prev_dataset = (
                _r2_load_json(r2_client, r2_bucket, r2_key) if r2_client else None
            )
            if prev_dataset is None and symbol_path.exists():
                prev_dataset = load_existing_json(symbol_path, {})
            dataset = _merge_with_previous_dataset(dataset, prev_dataset, spec)
            symbol_path.write_text(
                json.dumps(dataset, ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
            if r2_client:
                _r2_put_json(
                    r2_client,
                    r2_bucket,
                    r2_key,
                    dataset,
                    cache_control="public, max-age=300",
                    compact=True,
                )
                r2_uploaded += 1
                r2_uploaded_keys.add(r2_key)
            meta_items.append(
                {
                    "key": dataset["key"],
                    "category": dataset["category"],
                    "sector": dataset.get("sector", ""),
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
            if (
                r2_client
                and symbol_path.exists()
                and r2_key not in r2_uploaded_keys
                and not _r2_head_exists(r2_client, r2_bucket, r2_key)
            ):
                fallback_payload = load_existing_json(symbol_path, {})
                if fallback_payload:
                    _r2_put_json(
                        r2_client,
                        r2_bucket,
                        r2_key,
                        fallback_payload,
                        cache_control="public, max-age=300",
                        compact=True,
                    )
                    r2_uploaded += 1
                    r2_uploaded_keys.add(r2_key)
                    print(f"[R2] Seeded missing fallback {r2_key}", flush=True)

    if meta_items:
        meta_payload = {
            "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "Yahoo Finance · ECOS · MOF · ECB · BIS · FRED",
            "items": meta_items,
        }
        INDICES_META_PATH.write_text(
            json.dumps(meta_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        if r2_client:
            _r2_put_json(
                r2_client,
                r2_bucket,
                "home/indices_meta.json",
                meta_payload,
                cache_control="public, max-age=300",
                compact=True,
            )
            r2_uploaded += 1

    conferences = fetch_merged_conferences(today_str=today_str)
    if conferences:
        conf_payload = {
            "updated_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "huggingface/ai-deadlines + official schedules",
            "conferences": conferences,
        }
        CONFERENCES_PATH.write_text(
            json.dumps(conf_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        if r2_client:
            _r2_put_json(
                r2_client,
                r2_bucket,
                "home/conferences.json",
                conf_payload,
                cache_control="public, max-age=3600",
                compact=True,
            )
            r2_uploaded += 1
    elif (
        r2_client
        and CONFERENCES_PATH.exists()
        and not _r2_head_exists(r2_client, r2_bucket, "home/conferences.json")
    ):
        fallback_conf = load_existing_json(CONFERENCES_PATH, {})
        if fallback_conf:
            _r2_put_json(
                r2_client,
                r2_bucket,
                "home/conferences.json",
                fallback_conf,
                cache_control="public, max-age=3600",
                compact=True,
            )
            r2_uploaded += 1

    if r2_client:
        print(
            f"[R2] Uploaded {r2_uploaded} objects to s3://{r2_bucket}/home/",
            flush=True,
        )


if __name__ == "__main__":
    main()
