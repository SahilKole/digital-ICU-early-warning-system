"""
Phase 4 - API Smoke Test Script
Tests all API endpoints with curl-like requests.
"""
import requests
import json
import time
from pathlib import Path


def run_smoke_test():
    """Run comprehensive API smoke test."""
    base_url = "http://localhost:8000"
    results = []

    def log(message):
        print(message)
        results.append(message)

    log("="*80)
    log("Phase 4 API Smoke Test")
    log("="*80)
    log(f"Base URL: {base_url}")
    log(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    log("")

    # Wait for server to be ready
    log("Waiting for API server to start...")
    for i in range(30):
        try:
            response = requests.get(f"{base_url}/health", timeout=2)
            if response.status_code == 200:
                log("API server is ready!")
                break
        except:
            time.sleep(1)
    else:
        log("ERROR: API server did not start in time")
        return

    log("")

    # Test 1: GET /health
    log("="*80)
    log("TEST 1: GET /health")
    log("="*80)
    try:
        response = requests.get(f"{base_url}/health")
        log(f"Request: GET {base_url}/health")
        log(f"Status Code: {response.status_code}")
        log(f"Response: {json.dumps(response.json(), indent=2)}")
        log("")
    except Exception as e:
        log(f"ERROR: {str(e)}")
        log("")

    # Test 2: GET /models/status
    log("="*80)
    log("TEST 2: GET /models/status")
    log("="*80)
    try:
        response = requests.get(f"{base_url}/models/status")
        log(f"Request: GET {base_url}/models/status")
        log(f"Status Code: {response.status_code}")
        log(f"Response: {json.dumps(response.json(), indent=2)}")
        log("")
    except Exception as e:
        log(f"ERROR: {str(e)}")
        log("")

    # Test 3: POST /predict (valid input)
    log("="*80)
    log("TEST 3: POST /predict (valid input)")
    log("="*80)
    valid_payload = {
        "patient_id": "TEST001",
        "measurements": [
            {
                "hr": 95, "sbp": 110, "dbp": 70, "map_bp": 83,
                "rr": 22, "temp": 38.5, "spo2": 94, "fio2": 0.4,
                "lactate": 2.5, "creatinine": 1.8, "bun": 30, "ph": 7.35
            }
            for _ in range(24)
        ]
    }
    try:
        response = requests.post(f"{base_url}/predict", json=valid_payload)
        log(f"Request: POST {base_url}/predict")
        log(f"Payload: {json.dumps(valid_payload, indent=2)[:200]}...")
        log(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            log(f"Response (summary):")
            log(f"  patient_id: {data.get('patient_id')}")
            log(f"  overall_risk: {data.get('overall_risk')}")
            log(f"  outcomes: {json.dumps(data.get('outcomes', {}), indent=4)}")
            log(f"  top_risk_factors: {len(data.get('top_risk_factors', []))} factors")
            log(f"  recommendations: {len(data.get('recommendations', []))} recommendations")
            log(f"  processing_time_ms: {data.get('processing_time_ms'):.1f}")
        else:
            log(f"Response: {response.text}")
        log("")
    except Exception as e:
        log(f"ERROR: {str(e)}")
        log("")

    # Test 4: POST /predict (invalid input - out of range)
    log("="*80)
    log("TEST 4: POST /predict (invalid input - out of range)")
    log("="*80)
    invalid_payload = {
        "patient_id": "TEST002",
        "measurements": [
            {
                "hr": 500,  # Invalid
                "sbp": 120, "dbp": 80, "map_bp": 93,
                "rr": 16, "temp": 37.0, "spo2": 98, "fio2": 0.21,
                "lactate": 1.5, "creatinine": 1.0, "bun": 20, "ph": 7.4
            }
            for _ in range(24)
        ]
    }
    try:
        response = requests.post(f"{base_url}/predict", json=invalid_payload)
        log(f"Request: POST {base_url}/predict")
        log(f"Payload: patient with hr=500 (invalid)")
        log(f"Status Code: {response.status_code}")
        log(f"Response: {response.text[:200]}")
        log("")
    except Exception as e:
        log(f"ERROR: {str(e)}")
        log("")

    # Test 5: POST /predict (invalid input - too many rows)
    log("="*80)
    log("TEST 5: POST /predict (invalid input - too many rows)")
    log("="*80)
    too_many_payload = {
        "patient_id": "TEST003",
        "measurements": [
            {
                "hr": 90, "sbp": 120, "dbp": 80, "map_bp": 93,
                "rr": 16, "temp": 37.0, "spo2": 98, "fio2": 0.21,
                "lactate": 1.5, "creatinine": 1.0, "bun": 20, "ph": 7.4
            }
            for _ in range(30)  # Too many
        ]
    }
    try:
        response = requests.post(f"{base_url}/predict", json=too_many_payload)
        log(f"Request: POST {base_url}/predict")
        log(f"Payload: 30 measurements (max is 24)")
        log(f"Status Code: {response.status_code}")
        log(f"Response: {response.text[:200]}")
        log("")
    except Exception as e:
        log(f"ERROR: {str(e)}")
        log("")

    # Test 6: POST /predict/batch
    log("="*80)
    log("TEST 6: POST /predict/batch")
    log("="*80)
    batch_payload = [
        {
            "patient_id": f"BATCH{i:03d}",
            "measurements": [
                {
                    "hr": 85 + i, "sbp": 120, "dbp": 80, "map_bp": 93,
                    "rr": 16, "temp": 37.0, "spo2": 98, "fio2": 0.21,
                    "lactate": 1.5, "creatinine": 1.0, "bun": 20, "ph": 7.4
                }
                for _ in range(24)
            ]
        }
        for i in range(3)
    ]
    try:
        response = requests.post(f"{base_url}/predict/batch", json=batch_payload)
        log(f"Request: POST {base_url}/predict/batch")
        log(f"Payload: 3 patients")
        log(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            log(f"Response:")
            log(f"  total_processed: {data.get('total_processed')}")
            log(f"  total_errors: {data.get('total_errors')}")
        else:
            log(f"Response: {response.text[:200]}")
        log("")
    except Exception as e:
        log(f"ERROR: {str(e)}")
        log("")

    # Save results
    log("="*80)
    log("Smoke Test Complete")
    log("="*80)

    output_dir = Path("reports/phase4")
    output_path = output_dir / "api_smoke_test.txt"

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(results))

    print(f"\nResults saved to: {output_path}")


if __name__ == '__main__':
    run_smoke_test()
