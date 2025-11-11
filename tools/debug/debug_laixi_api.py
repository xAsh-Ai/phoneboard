"""
Laixi API 구조 디버깅 스크립트
실제 Laixi API 엔드포인트와 응답 구조 확인
"""

import requests
import json
import sys
import io

# Fix console encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE_URL = "http://localhost:8080"

print("=" * 70)
print("Laixi API Structure Debug")
print("=" * 70)

# Test various possible endpoints
endpoints = [
    "/api/health",
    "/api/devices",
    "/api/device/list",
    "/devices",
    "/device",
    "/api/v1/devices",
    "/",
    "/api"
]

print("\n1. Testing common API endpoints...")
print("-" * 70)

for endpoint in endpoints:
    url = f"{BASE_URL}{endpoint}"
    try:
        response = requests.get(url, timeout=2)
        print(f"\n[{response.status_code}] {endpoint}")

        if response.status_code == 200:
            try:
                data = response.json()
                print(f"Response (JSON): {json.dumps(data, indent=2, ensure_ascii=False)[:500]}")
            except:
                print(f"Response (Text): {response.text[:500]}")
        elif response.status_code == 404:
            print("  → Not found")
        else:
            print(f"  → Status: {response.status_code}")

    except requests.ConnectionError:
        print(f"[FAIL] {endpoint} - Connection refused")
        break
    except requests.Timeout:
        print(f"[TIMEOUT] {endpoint}")
    except Exception as e:
        print(f"[ERROR] {endpoint} - {e}")

# Try to get device list with known device ID
print("\n\n2. Testing device-specific endpoints...")
print("-" * 70)

# Use first device from your screenshot
test_device_id = "988919484344525849"
device_endpoints = [
    f"/api/devices/{test_device_id}",
    f"/api/devices/{test_device_id}/info",
    f"/api/device/{test_device_id}",
    f"/device/{test_device_id}",
    f"/devices/{test_device_id}"
]

for endpoint in device_endpoints:
    url = f"{BASE_URL}{endpoint}"
    try:
        response = requests.get(url, timeout=2)
        print(f"\n[{response.status_code}] {endpoint}")

        if response.status_code == 200:
            try:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2, ensure_ascii=False)[:500]}")
            except:
                print(f"Response (Text): {response.text[:500]}")

    except requests.ConnectionError:
        print(f"[FAIL] Connection refused")
        break
    except Exception as e:
        print(f"[ERROR] {e}")

# Check if there's API documentation
print("\n\n3. Looking for API documentation...")
print("-" * 70)

doc_endpoints = [
    "/docs",
    "/api-docs",
    "/swagger",
    "/api/docs",
    "/help"
]

for endpoint in doc_endpoints:
    url = f"{BASE_URL}{endpoint}"
    try:
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            print(f"✓ Found documentation at: {endpoint}")
            print(f"  Content-Type: {response.headers.get('content-type')}")
    except:
        pass

print("\n" + "=" * 70)
print("Debug completed!")
print("=" * 70)
