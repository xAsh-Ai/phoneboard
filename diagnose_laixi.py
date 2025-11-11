#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Laixi API 연결 진단 스크립트

Laixi가 켜져있는데도 API를 사용할 수 없는 문제를 진단합니다.
"""

import sys
import os
import time
import json
from pathlib import Path
import subprocess
import requests

# Windows 콘솔 인코딩 설정
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))

from src.laixi.laixi_api_client import LaixiAPIClient

print("=" * 70)
print("[Laixi API 연결 진단]")
print("=" * 70)

# 1. 기본 정보
print("\n[1] 기본 정보")
print("-" * 70)

print("Python 버전:", sys.version.split()[0])
print("작업 디렉토리:", Path.cwd())

# 2. ADB 상태
print("\n[2] ADB 디바이스 상태")
print("-" * 70)

try:
    result = subprocess.run(
        "adb devices",
        shell=True,
        capture_output=True,
        text=True,
        timeout=5
    )
    output = result.stdout
    print(output)
    
    if "device" in output and "offline" not in output:
        print("[OK] ADB 디바이스 정상")
    else:
        print("[WARNING] ADB 디바이스 상태 확인 필요")
except Exception as e:
    print(f"[ERROR] ADB 확인 실패: {e}")

# 3. Laixi API 클라이언트 초기화
print("\n[3] Laixi API 클라이언트 초기화")
print("-" * 70)

try:
    client = LaixiAPIClient()
    print("[OK] LaixiAPIClient 생성됨")
    print(f"    - Base URL: {client.base_url}")
    print(f"    - Timeout: {client.timeout}초")
except Exception as e:
    print(f"[ERROR] LaixiAPIClient 초기화 실패: {e}")
    sys.exit(1)

# 4. Laixi 서버 연결 테스트
print("\n[4] Laixi 서버 연결 테스트")
print("-" * 70)

# 4-1) Health check
try:
    print("Health check 시도...")
    response = requests.get(
        f"{client.base_url}/api/health",
        timeout=5
    )
    print(f"    상태 코드: {response.status_code}")
    if response.status_code == 200:
        print("[OK] Health check 성공 (서버 응답함)")
    else:
        print(f"[WARNING] Health check 응답: {response.text}")
except requests.ConnectionError as e:
    print(f"[ERROR] 연결 실패: {e}")
    print("\n    가능한 원인:")
    print("    1. Laixi 앱이 실행되지 않음")
    print("    2. Laixi API 포트가 막혀있음")
    print("    3. Windows 방화벽 설정")
    print("    4. localhost:5037이 아닌 다른 포트 사용")
except requests.Timeout:
    print(f"[ERROR] 타임아웃: 서버가 응답하지 않음")
except Exception as e:
    print(f"[ERROR] 요청 실패: {e}")

# 4-2) is_available() 메서드 테스트
print("\nis_available() 메서드 테스트...")
try:
    is_available = client.is_available()
    print(f"    결과: {is_available}")
    if is_available:
        print("[OK] Laixi API 사용 가능")
    else:
        print("[ERROR] Laixi API를 사용할 수 없음")
except Exception as e:
    print(f"[ERROR] is_available() 실행 실패: {e}")
    is_available = False

# 5. Laixi 디바이스 목록 조회
print("\n[5] Laixi 디바이스 목록 조회")
print("-" * 70)

devices = []
try:
    devices = client.list_devices()
    print(f"[OK] 조회 성공: {len(devices)}개 디바이스")
    
    if devices:
        for i, device in enumerate(devices, 1):
            print(f"    {i}. {device.get('name')} (ID: {device.get('id')})")
    else:
        print("[WARNING] Laixi에 등록된 디바이스가 없음")
        print("\n    해결책:")
        print("    1. Laixi 앱 메인 화면에서 디바이스 추가")
        print("    2. 디바이스에서 ADB 연결 허용")
        print("    3. Laixi 앱 새로고침")
        
except Exception as e:
    print(f"[ERROR] 디바이스 목록 조회 실패: {e}")
    print(f"    오류 타입: {type(e).__name__}")
    print(f"    오류 메시지: {str(e)}")

# 6. 네트워크 진단
print("\n[6] 네트워크 진단")
print("-" * 70)

try:
    import socket
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    
    result = sock.connect_ex(('127.0.0.1', 5037))
    sock.close()
    
    if result == 0:
        print("[OK] localhost:5037 포트 열려있음")
    else:
        print("[ERROR] localhost:5037 포트 닫혀있음")
        print("\n    해결책:")
        print("    1. Laixi 앱 설정에서 API 포트 확인")
        print("    2. Windows 방화벽 확인 (Laixi 포트 허용)")
        print("    3. Laixi 앱 재시작")
        
except Exception as e:
    print(f"[WARNING] 포트 확인 실패: {e}")

# 7. Laixi 설정 확인
print("\n[7] Laixi 설정 확인")
print("-" * 70)

config_path = Path("config/laixi_google_login_config.json")
if config_path.exists():
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        print(f"[OK] 설정 파일 발견: {config_path}")
        print(f"    - ADB 디바이스: {config.get('device_id')}")
        print(f"    - Laixi 디바이스: {config.get('laixi_device_name')}")
        print(f"    - Google 이메일: {config.get('google_email')}")
    except Exception as e:
        print(f"[ERROR] 설정 파일 읽기 실패: {e}")
else:
    print(f"[WARNING] 설정 파일 없음: {config_path}")
    print("           laixi_quick_setup.py를 먼저 실행하세요")

# 8. 종합 진단
print("\n[8] 종합 진단 및 해결책")
print("-" * 70)

if is_available:
    print("[OK] Laixi API 정상 작동 중")
    print("\n다음 단계:")
    print("  1. laixi_quick_setup.py 실행")
    print("  2. test_laixi_hybrid_login.py 실행")
else:
    print("[ERROR] Laixi API를 사용할 수 없음")
    print("\n해결 순서:")
    print("\n[1] Laixi 앱 상태 확인")
    print("    - Laixi 앱이 실행 중인가?")
    print("    - 메인 화면에 디바이스가 표시되는가?")
    
    print("\n[2] Laixi API 서버 확인")
    print("    - Laixi 앱 설정 - API 활성화 확인")
    print("    - 포트 번호 확인 (기본값: 5037)")
    
    print("\n[3] 방화벽 확인")
    print("    - Windows 방화벽에서 Laixi 허용")
    print("    - 방화벽 설정 - 앱 허용")
    
    print("\n[4] Laixi 재시작")
    print("    - Laixi 앱 완전히 종료")
    print("    - Laixi 앱 다시 실행")
    print("    - 이 진단 스크립트 다시 실행")
    
    print("\n[5] 대체 방법 (Laixi 없이 진행)")
    print("    - test_laixi_hybrid_login.py에서")
    print("    - use_laixi_primary = False 로 설정")
    print("    - ADB만으로 자동화 진행 (성공률 30-50%)")

print("\n" + "=" * 70)
print("진단 완료")
print("=" * 70)

# 결과 저장
result = {
    "laixi_available": is_available,
    "device_count": len(devices) if devices else 0,
    "timestamp": time.time()
}

result_path = Path("test_results/laixi_diagnosis.json")
result_path.parent.mkdir(parents=True, exist_ok=True)

with open(result_path, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(f"\n결과 저장: {result_path}")
