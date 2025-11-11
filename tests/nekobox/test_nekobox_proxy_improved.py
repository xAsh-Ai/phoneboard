#!/usr/bin/env python3
"""
NekoBox SOCKS5 프록시 자동 테스트 (개선 버전)

개선 사항:
- 대기 시간 증가 (안정성)
- UI 다이얼로그 처리 개선
- 브라우저 테스트 추가
- 재시도 로직
- 더 정확한 성공 여부 판단
- 배터리 최적화 제외
"""

import subprocess
import time
import json
import sys
import re
from typing import Dict, List, Tuple, Optional

# Force unbuffered output
sys.stdout = open(sys.stdout.fileno(), mode='w', buffering=1)

PROXIES = [
    ("211.241.190.9", 5009),
    ("211.254.24.120", 4020),
    ("211.254.24.43", 4043),
    ("211.254.24.61", 4061),
    ("211.254.24.98", 4098),
    ("211.254.26.175", 5075),
    ("211.254.28.68", 5068),
    ("211.254.38.140", 2040),
    ("211.254.52.150", 2050),
    ("211.254.60.16", 2016),
    ("211.254.69.212", 2012),
    ("211.254.70.135", 2035),
    ("211.254.70.227", 3027),
    ("211.254.70.242", 3042),
    ("211.254.72.66", 3066),
    ("211.254.74.11", 3111),
]

USERNAME = "nicegolf"
PASSWORD = "1234"
DEVICE_ID = "988919484344525849"

# 설정
MAX_RETRIES = 2
CONNECTION_WAIT_TIME = 20  # 7초 → 20초로 증가
BROWSER_TEST_TIMEOUT = 30  # 브라우저 테스트 타임아웃


def adb(cmd):
    """Execute ADB command"""
    full_cmd = f'adb -s {DEVICE_ID} shell "{cmd}"'
    result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True, timeout=30, encoding='utf-8', errors='ignore')
    return result.stdout.strip()


def adb_tap(x, y):
    """Tap at coordinates"""
    adb(f"input tap {x} {y}")
    time.sleep(0.5)


def adb_text(text):
    """Input text"""
    adb(f"input text '{text}'")
    time.sleep(0.5)


def clear_field_and_input(text):
    """Clear field completely and input new text"""
    adb("input keyevent KEYCODE_MOVE_END")
    for _ in range(40):  # 30 → 40으로 증가
        adb("input keyevent KEYCODE_DEL")
    time.sleep(0.5)
    adb_text(text)
    time.sleep(0.5)


def dismiss_any_dialogs():
    """다이얼로그가 있으면 닫기"""
    try:
        # BACK 버튼으로 다이얼로그 닫기
        adb("input keyevent KEYCODE_BACK")
        time.sleep(0.5)
    except:
        pass


def wait_for_dialog_close(max_wait=5):
    """다이얼로그가 닫힐 때까지 대기"""
    for _ in range(max_wait):
        adb("uiautomator dump")
        xml_content = adb("cat /sdcard/window_dump.xml")
        if "确定" not in xml_content and "OK" not in xml_content:
            return True
        time.sleep(1)
    return False


def disable_battery_optimization():
    """NekoBox 배터리 최적화 제외"""
    try:
        print("  배터리 최적화 제외 설정 중...")
        adb("dumpsys deviceidle whitelist +moe.nb4a")
        time.sleep(1)
        print("  배터리 최적화 제외 완료")
    except Exception as e:
        print(f"  배터리 최적화 설정 실패: {e}")


def create_socks5_profile(server, port):
    """Create SOCKS5 profile with improved reliability"""
    print(f"  프로필 생성: {server}:{port}")

    try:
        # NekoBox 열기
        adb("am start -n moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity")
        time.sleep(3)

        # 기존 프로필 삭제 (있으면)
        adb_tap(968, 392)  # Delete button
        time.sleep(1)

        # Menu -> Add server
        adb_tap(1010, 182)  # More options
        time.sleep(1.5)

        adb_tap(667, 210)  # Add server configuration
        time.sleep(1.5)

        # 다이얼로그 확인 및 Manual input 클릭
        adb("uiautomator dump")
        time.sleep(0.5)

        adb_tap(681, 882)  # Manual input (手动输入)
        time.sleep(2)

        # SOCKS 선택
        adb_tap(737, 363)
        time.sleep(2)

        # Server field
        print(f"    서버 주소 입력: {server}")
        adb_tap(540, 1135)
        time.sleep(1)
        clear_field_and_input(server)

        # OK 버튼 확인 및 클릭
        adb_tap(856, 947)
        time.sleep(1)
        wait_for_dialog_close()

        # Port field
        print(f"    포트 입력: {port}")
        adb_tap(540, 1403)
        time.sleep(1)
        clear_field_and_input(str(port))

        adb_tap(856, 947)  # OK
        time.sleep(1)
        wait_for_dialog_close()

        # Scroll to username
        adb("input swipe 540 1500 540 800 300")
        time.sleep(1)

        # Username field
        print(f"    사용자명 입력: {USERNAME}")
        adb_tap(540, 970)
        time.sleep(1)
        clear_field_and_input(USERNAME)

        adb_tap(856, 947)  # OK
        time.sleep(1)
        wait_for_dialog_close()

        # Scroll to password
        adb("input swipe 540 1500 540 800 300")
        time.sleep(1)

        # Password field
        print(f"    비밀번호 입력")
        adb_tap(540, 1238)
        time.sleep(1)
        clear_field_and_input(PASSWORD)

        adb_tap(856, 947)  # OK
        time.sleep(1)
        wait_for_dialog_close()

        # Save profile
        print(f"    프로필 저장")
        adb_tap(856, 182)  # Apply button
        time.sleep(3)

        return True

    except Exception as e:
        print(f"    프로필 생성 오류: {e}")
        dismiss_any_dialogs()
        return False


def connect_vpn():
    """Connect VPN with extended wait time"""
    print(f"  VPN 연결 중 (대기: {CONNECTION_WAIT_TIME}초)...")
    adb_tap(540, 1598)  # FAB connect button
    time.sleep(CONNECTION_WAIT_TIME)  # 7초 → 20초로 증가


def disconnect_vpn():
    """Disconnect VPN"""
    print("  VPN 연결 해제...")
    adb_tap(540, 1411)  # Stop button
    time.sleep(3)


def cleanup_proxy_settings():
    """Clean up system proxy settings after testing"""
    print("  시스템 프록시 설정 제거 중...")
    try:
        adb("settings put global http_proxy :0")
        adb("settings delete global global_http_proxy_host")
        adb("settings delete global global_http_proxy_port")
        print("  시스템 프록시 설정 제거 완료")
    except Exception as e:
        print(f"  프록시 설정 제거 실패: {e}")


def test_browser_loading():
    """브라우저로 실제 페이지 로딩 테스트"""
    try:
        print("  브라우저 테스트: m.naver.com 로딩 중...")

        # Chrome 열기
        adb("am start -a android.intent.action.VIEW -d http://m.naver.com")
        time.sleep(BROWSER_TEST_TIMEOUT)

        # 페이지 로딩 확인 (UI dump로 "naver" 문자열 확인)
        adb("uiautomator dump")
        xml_content = adb("cat /sdcard/window_dump.xml")

        # Chrome 닫기
        adb("am force-stop com.android.chrome")
        time.sleep(1)

        # 성공 여부 판단
        if "naver" in xml_content.lower() or "검색" in xml_content:
            print("  브라우저 테스트: [OK] 페이지 로딩 성공")
            return True
        else:
            print("  브라우저 테스트: [FAIL] 페이지 로딩 실패")
            return False

    except Exception as e:
        print(f"  브라우저 테스트 오류: {e}")
        return False


def check_result_improved():
    """Check connection result with improved accuracy"""
    print("  연결 상태 확인 중...")

    try:
        # UI 덤프
        adb("uiautomator dump")
        xml_content = adb("cat /sdcard/window_dump.xml")

        # 1. Success 메시지 확인
        has_success = "Success" in xml_content or "成功" in xml_content

        # 2. 트래픽 확인 (KB 또는 MB)
        has_traffic = False
        traffic_patterns = [
            r'(\d+\.?\d*)\s*KB',  # "35.15KB" 형태
            r'(\d+\.?\d*)\s*MB',  # "10.41MB" 형태
            r'(\d+\.?\d*)\s*KB/s',  # "12.3KB/s" 형태
            r'(\d+\.?\d*)\s*MB/s',  # "1.2MB/s" 형태
        ]

        for pattern in traffic_patterns:
            matches = re.findall(pattern, xml_content)
            if matches:
                # 0이 아닌 트래픽 값이 있는지 확인
                for match in matches:
                    if float(match) > 0:
                        has_traffic = True
                        break
                if has_traffic:
                    break

        # 3. 0B/s 체크 (실패 표시)
        has_zero_traffic = "0B/s" in xml_content or "0 B/s" in xml_content

        # 결과 판단
        if has_success and has_traffic:
            return "[OK] SUCCESS (with traffic)"
        elif has_success and not has_zero_traffic:
            return "[OK] SUCCESS (waiting for traffic)"
        elif has_zero_traffic:
            return "[FAIL] FAILED (no traffic - 0B/s)"
        else:
            return "[UNKNOWN] Status unclear"

    except Exception as e:
        print(f"  상태 확인 오류: {e}")
        return "[ERROR] Check failed"


def test_single_proxy(server, port, attempt=1):
    """Test single proxy with retry logic"""
    try:
        print(f"    시도 {attempt}/{MAX_RETRIES}")

        # 프로필 생성
        if not create_socks5_profile(server, port):
            return None

        # VPN 연결
        connect_vpn()

        # 연결 상태 확인
        result = check_result_improved()
        print(f"  초기 결과: {result}")

        # SUCCESS인데 트래픽이 없으면 브라우저 테스트
        if "SUCCESS" in result and "waiting for traffic" in result:
            print("  트래픽 대기 중, 브라우저 테스트 실행...")
            if test_browser_loading():
                # 브라우저 테스트 후 다시 확인
                time.sleep(5)
                result = check_result_improved()
                print(f"  최종 결과: {result}")

        # VPN 연결 해제
        disconnect_vpn()

        return result

    except Exception as e:
        print(f"  프록시 테스트 오류: {e}")
        disconnect_vpn()
        return f"[ERROR] {str(e)}"


def main():
    print("=" * 70)
    print("NekoBox SOCKS5 프록시 자동 테스트 (개선 버전)")
    print("=" * 70)
    print(f"대기 시간: {CONNECTION_WAIT_TIME}초")
    print(f"재시도 횟수: {MAX_RETRIES}회")
    print()

    # 배터리 최적화 제외
    disable_battery_optimization()
    print()

    results = []

    for i, (server, port) in enumerate(PROXIES, 1):
        print(f"[{i}/16] 테스트: {server}:{port}")
        print("-" * 70)

        result = None
        for attempt in range(1, MAX_RETRIES + 1):
            result = test_single_proxy(server, port, attempt)

            if result and "[OK]" in result:
                # 성공하면 재시도 중단
                break
            elif attempt < MAX_RETRIES:
                print(f"  재시도 대기 중...")
                time.sleep(5)

        # 결과 저장
        results.append({
            "server": server,
            "port": port,
            "result": result or "[ERROR] All attempts failed"
        })

        print(f"  최종 결과: {results[-1]['result']}")
        print()

    # Summary
    print("=" * 70)
    print("테스트 결과 요약")
    print("=" * 70)

    working = []
    failed = []

    for r in results:
        status_line = f"{r['server']}:{r['port']:5d} - {r['result']}"
        print(status_line)

        if "[OK]" in r['result']:
            working.append((r['server'], r['port']))
        else:
            failed.append((r['server'], r['port']))

    print()
    print("=" * 70)
    print(f"[OK] 작동하는 프록시: {len(working)}/16")
    print(f"[FAIL] 실패한 프록시: {len(failed)}/16")
    print("=" * 70)

    if working:
        print()
        print("작동하는 프록시 목록:")
        for server, port in working:
            print(f"  {server}:{port}")

    # 결과 저장
    with open("proxy_test_results_improved.json", "w", encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print()
    print("결과 저장: proxy_test_results_improved.json")

    # 시스템 프록시 설정 정리
    print()
    print("=" * 70)
    cleanup_proxy_settings()
    print("=" * 70)


if __name__ == "__main__":
    main()
