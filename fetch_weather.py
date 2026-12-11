#!/usr/bin/env python3
"""Fetch current Hong Kong weather from Open-Meteo and append to data.json."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HK_TZ = ZoneInfo("Asia/Hong_Kong")

DEFAULT_LAT = 22.44
DEFAULT_LON = 114.06
DEFAULT_LOCATION = "新界 • 錦田監測點"
DEFAULT_OUTPUT = "data.json"

WMO_WEATHER_CODES: dict[int, str] = {
    0: "晴朗",
    1: "大致天晴",
    2: "部分時間有陽光",
    3: "密雲",
    45: "有霧",
    48: "結霜霧",
    51: "微細毛毛雨",
    53: "毛毛雨",
    55: "密毛毛雨",
    56: "微細凍毛毛雨",
    57: "密凍毛毛雨",
    61: "微雨",
    63: "中雨",
    65: "大雨",
    66: "微凍雨",
    67: "大凍雨",
    71: "微雪",
    73: "中雪",
    75: "大雪",
    77: "雪粒",
    80: "微驟雨",
    81: "驟雨",
    82: "狂驟雨",
    85: "微陣雪",
    86: "大陣雪",
    95: "雷暴",
    96: "雷暴伴輕微冰雹",
    99: "雷暴伴強冰雹",
}


def describe_weather_code(code: int) -> str:
    return WMO_WEATHER_CODES.get(code, f"天氣代碼 {code}")


def http_get_json(url: str, timeout: int = 20) -> dict:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "hk-weather-tracker/1.0 (+https://open-meteo.com)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_current_weather(lat: float, lon: float) -> dict:
    params = urllib.parse.urlencode(
        {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code",
            "timezone": "Asia/Hong_Kong",
        }
    )
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    payload = http_get_json(url)
    current = payload.get("current")
    if not current:
        raise ValueError("Open-Meteo response missing 'current' field")

    now_hk = datetime.now(HK_TZ).replace(microsecond=0)
    raw_obs = current.get("time")
    observed_at = f"{raw_obs}:00+08:00" if raw_obs and len(raw_obs) == 16 else (raw_obs or now_hk.isoformat())
    code = int(current["weather_code"])
    temp_c = round(float(current["temperature_2m"]), 1)
    feels_like_raw = current.get("apparent_temperature")
    feels_like_c = round(float(feels_like_raw), 1) if feels_like_raw is not None else temp_c

    return {
        "timestamp": now_hk.isoformat(),
        "observed_at": observed_at,
        "temperature_c": temp_c,
        "feels_like_c": feels_like_c,
        "humidity_pct": int(round(float(current["relative_humidity_2m"]))),
        "weather_code": code,
        "weather_label": describe_weather_code(code),
    }


def fetch_backfill_records(lat: float, lon: float, days: int) -> list[dict]:
    """Fetch real Open-Meteo hourly observations at 08:00 and 20:00 HKT for past N days."""
    params = urllib.parse.urlencode(
        {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "hourly": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code",
            "past_days": str(days),
            "forecast_days": "1",
            "timezone": "Asia/Hong_Kong",
        }
    )
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    payload = http_get_json(url)
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    temps = hourly.get("temperature_2m") or []
    feels = hourly.get("apparent_temperature") or []
    hums = hourly.get("relative_humidity_2m") or []
    codes = hourly.get("weather_code") or []

    now_hk = datetime.now(HK_TZ)
    cutoff = now_hk - timedelta(minutes=30)
    records: list[dict] = []

    for idx, t_str in enumerate(times):
        if not (t_str.endswith("T08:00") or t_str.endswith("T20:00")):
            continue
        temp = temps[idx] if idx < len(temps) else None
        hum = hums[idx] if idx < len(hums) else None
        code = codes[idx] if idx < len(codes) else None
        feel = feels[idx] if idx < len(feels) else None
        if temp is None or hum is None or code is None:
            continue
        dt = datetime.fromisoformat(f"{t_str}:00+08:00")
        if dt >= cutoff:
            continue
        code_int = int(code)
        temp_c = round(float(temp), 1)
        feels_like_c = round(float(feel), 1) if feel is not None else temp_c
        records.append(
            {
                "timestamp": dt.isoformat(),
                "observed_at": dt.isoformat(),
                "temperature_c": temp_c,
                "feels_like_c": feels_like_c,
                "humidity_pct": int(round(float(hum))),
                "weather_code": code_int,
                "weather_label": describe_weather_code(code_int),
            }
        )
    return records


def load_data(path: Path, lat: float, lon: float, location_name: str) -> dict:
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return {
                "location": {
                    "name": location_name,
                    "latitude": lat,
                    "longitude": lon,
                    "timezone": "Asia/Hong_Kong",
                },
                "updated_at": None,
                "records": data,
            }
        data.setdefault("records", [])
        data["location"] = {
            "name": location_name,
            "latitude": lat,
            "longitude": lon,
            "timezone": "Asia/Hong_Kong",
        }
        return data

    return {
        "location": {
            "name": location_name,
            "latitude": lat,
            "longitude": lon,
            "timezone": "Asia/Hong_Kong",
        },
        "updated_at": None,
        "records": [],
    }


def save_data(path: Path, data: dict) -> None:
    tmp_path = path.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp_path.replace(path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch Hong Kong weather from Open-Meteo and append to data.json")
    parser.add_argument(
        "--lat",
        type=float,
        default=float(os.getenv("WEATHER_LAT", DEFAULT_LAT)),
        help=f"Latitude (default: {DEFAULT_LAT} / env WEATHER_LAT)",
    )
    parser.add_argument(
        "--lon",
        type=float,
        default=float(os.getenv("WEATHER_LON", DEFAULT_LON)),
        help=f"Longitude (default: {DEFAULT_LON} / env WEATHER_LON)",
    )
    parser.add_argument(
        "--location",
        type=str,
        default=os.getenv("WEATHER_LOCATION", DEFAULT_LOCATION),
        help=f"Location display name (default: {DEFAULT_LOCATION} / env WEATHER_LOCATION)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(os.getenv("WEATHER_OUTPUT", DEFAULT_OUTPUT)),
        help=f"Output JSON file path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--backfill-days",
        type=int,
        default=0,
        help="Optional: seed past N days of real 08:00 & 20:00 HKT records before appending current reading",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    data = load_data(args.output, args.lat, args.lon, args.location)

    try:
        if args.backfill_days > 0 and len(data["records"]) == 0:
            backfill = fetch_backfill_records(args.lat, args.lon, args.backfill_days)
            data["records"].extend(backfill)
            print(f"Seeded {len(backfill)} historical Open-Meteo records (past {args.backfill_days} days, 08:00 & 20:00 HKT).")

        record = fetch_current_weather(args.lat, args.lon)
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as exc:
        print(f"Error fetching weather data from Open-Meteo: {exc}", file=sys.stderr)
        return 1

    data["records"].append(record)
    data["updated_at"] = record["timestamp"]
    save_data(args.output, data)

    print(
        f"Appended weather record for {args.location} ({args.lat}, {args.lon}): "
        f"{record['temperature_c']}°C (feels {record['feels_like_c']}°C), {record['humidity_pct']}%, "
        f"WMO {record['weather_code']} ({record['weather_label']}) @ {record['timestamp']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
