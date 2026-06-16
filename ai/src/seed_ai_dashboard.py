"""
MSPR 2 MECHA - Seed demo predictions for Grafana AI dashboard

Objectif
--------
Ce script insère plusieurs prédictions IA dans PostgreSQL via l'API.

Il est utile pour la soutenance :
- le dashboard Grafana n'est pas vide ;
- plusieurs usines et machines apparaissent ;
- les niveaux normal, warning et critical sont visibles.

Prérequis
---------
Lancer l'API avec PostgreSQL :

python -m uvicorn ai.src.api_db:app --host 0.0.0.0 --port 8001 --reload

Puis exécuter :

python ai/src/seed_ai_dashboard.py
"""

from __future__ import annotations

import argparse
import json
import time
from typing import Any, Dict, List
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def http_get(base_url: str, path: str) -> Dict[str, Any]:
    url = f"{base_url.rstrip('/')}{path}"

    with urlopen(url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def http_post_json(base_url: str, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    url = f"{base_url.rstrip('/')}{path}"

    data = json.dumps(payload).encode("utf-8")

    request = Request(
        url=url,
        data=data,
        headers={
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def build_demo_payloads() -> List[Dict[str, Any]]:
    return [
        {
            "plant_code": "PLANT_ES_ZAZ",
            "plant_name": "MECHA_ES_Zaragoza",
            "country": "Spain",
            "line_code": "LINE_ES_B_PM",
            "line_name": "Precision Machining B",
            "machine_code": "CNC-02",
            "machine_type": "CNC",
            "machine_role": "Finishing machining",
            "state": "RUN",
            "shift": "afternoon",
            "temperature_c": 41.2,
            "vibration_rms": 0.34,
            "power_kw": 8.1,
            "cycle_time_s": 66.0,
            "good_count": 13,
            "scrap_count": 2,
            "days_since_maintenance": 82,
            "downtime_last_24h_min": 45.0,
            "hour": 15,
            "day_of_week": 2,
            "temperature_c_rolling_1h": 40.6,
            "temperature_c_rolling_6h": 38.4,
            "vibration_rms_rolling_1h": 0.32,
            "vibration_rms_rolling_6h": 0.23,
            "power_kw_rolling_1h": 7.9,
            "power_kw_rolling_6h": 6.9,
            "cycle_time_s_rolling_1h": 66.0,
            "cycle_time_s_rolling_6h": 59.0
        },
        {
            "plant_code": "PLANT_FR_TLS",
            "plant_name": "MECHA_FR_Toulouse",
            "country": "France",
            "line_code": "LINE_FR_A_PM",
            "line_name": "Precision Machining A",
            "machine_code": "CNC-01",
            "machine_type": "CNC",
            "machine_role": "Rough machining",
            "state": "RUN",
            "shift": "morning",
            "temperature_c": 40.3,
            "vibration_rms": 0.27,
            "power_kw": 7.4,
            "cycle_time_s": 57.0,
            "good_count": 15,
            "scrap_count": 1,
            "days_since_maintenance": 68,
            "downtime_last_24h_min": 22.0,
            "hour": 10,
            "day_of_week": 2,
            "temperature_c_rolling_1h": 39.8,
            "temperature_c_rolling_6h": 37.7,
            "vibration_rms_rolling_1h": 0.26,
            "vibration_rms_rolling_6h": 0.19,
            "power_kw_rolling_1h": 7.2,
            "power_kw_rolling_6h": 6.4,
            "cycle_time_s_rolling_1h": 57.0,
            "cycle_time_s_rolling_6h": 52.0
        },
        {
            "plant_code": "PLANT_FR_LYO",
            "plant_name": "MECHA_FR_Lyon",
            "country": "France",
            "line_code": "LINE_FR_C_PM",
            "line_name": "Precision Machining C",
            "machine_code": "CNC-01",
            "machine_type": "CNC",
            "machine_role": "Rough machining",
            "state": "RUN",
            "shift": "morning",
            "temperature_c": 34.5,
            "vibration_rms": 0.13,
            "power_kw": 5.5,
            "cycle_time_s": 45.0,
            "good_count": 18,
            "scrap_count": 0,
            "days_since_maintenance": 18,
            "downtime_last_24h_min": 0.0,
            "hour": 9,
            "day_of_week": 1
        },
        {
            "plant_code": "PLANT_FR_LIL",
            "plant_name": "MECHA_FR_Lille",
            "country": "France",
            "line_code": "LINE_FR_D_PM",
            "line_name": "Precision Machining D",
            "machine_code": "CNC-02",
            "machine_type": "CNC",
            "machine_role": "Finishing machining",
            "state": "RUN",
            "shift": "afternoon",
            "temperature_c": 37.8,
            "vibration_rms": 0.21,
            "power_kw": 6.8,
            "cycle_time_s": 55.0,
            "good_count": 16,
            "scrap_count": 1,
            "days_since_maintenance": 47,
            "downtime_last_24h_min": 8.0,
            "hour": 16,
            "day_of_week": 3,
            "temperature_c_rolling_1h": 38.1,
            "temperature_c_rolling_6h": 36.7,
            "vibration_rms_rolling_1h": 0.22,
            "vibration_rms_rolling_6h": 0.18,
            "power_kw_rolling_1h": 6.9,
            "power_kw_rolling_6h": 6.3,
            "cycle_time_s_rolling_1h": 55.0,
            "cycle_time_s_rolling_6h": 53.0
        },
        {
            "plant_code": "PLANT_ES_VLC",
            "plant_name": "MECHA_ES_Valencia",
            "country": "Spain",
            "line_code": "LINE_ES_E_PM",
            "line_name": "Precision Machining E",
            "machine_code": "QC-01",
            "machine_type": "QC",
            "machine_role": "Quality control",
            "state": "RUN",
            "shift": "morning",
            "temperature_c": 29.0,
            "vibration_rms": 0.05,
            "power_kw": 1.4,
            "cycle_time_s": 32.0,
            "good_count": 9,
            "scrap_count": 0,
            "days_since_maintenance": 12,
            "downtime_last_24h_min": 0.0,
            "hour": 8,
            "day_of_week": 1
        }
    ]


def seed_predictions(base_url: str, repeat: int, delay_seconds: float) -> None:
    print(f"API base URL: {base_url}")

    print("Initializing DB schema...")
    init_result = http_post_json(base_url, "/db/init", {})
    print(f"DB init status: {init_result.get('status')}")

    payloads = build_demo_payloads()

    inserted = 0

    for cycle in range(repeat):
        print(f"\nCycle {cycle + 1}/{repeat}")

        for payload in payloads:
            try:
                result = http_post_json(base_url, "/predict-and-store", payload)
                prediction = result.get("prediction", {})

                print(
                    "- stored "
                    f"{prediction.get('plant_code')} / {prediction.get('machine_code')} "
                    f"risk={prediction.get('risk_score')} "
                    f"level={prediction.get('risk_level')}"
                )

                inserted += 1
                time.sleep(delay_seconds)

            except HTTPError as error:
                body = error.read().decode("utf-8", errors="replace")
                print(f"HTTP error {error.code}: {body}")

            except URLError as error:
                print(f"Connection error: {error}")
                raise

    latest = http_get(base_url, "/predictions/latest?limit=5")

    print("\nSeed complete.")
    print(f"Inserted predictions: {inserted}")
    print(f"Latest rows returned by API: {latest.get('count')}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed demo AI predictions for Grafana dashboard."
    )

    parser.add_argument(
        "--base-url",
        default="http://localhost:8001",
        help="Base URL of the api_db service.",
    )

    parser.add_argument(
        "--repeat",
        type=int,
        default=3,
        help="Number of times to insert the demo payloads.",
    )

    parser.add_argument(
        "--delay-seconds",
        type=float,
        default=0.2,
        help="Delay between inserts.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.repeat <= 0:
        raise ValueError("--repeat must be positive.")

    seed_predictions(
        base_url=args.base_url,
        repeat=args.repeat,
        delay_seconds=args.delay_seconds,
    )


if __name__ == "__main__":
    main()