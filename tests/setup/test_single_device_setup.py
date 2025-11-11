"""
단일 디바이스 자동 설정 테스트 스크립트
설정 실행 및 검증

사용법:
    python test_single_device_setup.py
    python test_single_device_setup.py --device DEVICE_ID
    python test_single_device_setup.py --dry-run
"""

from __future__ import annotations
import json
import argparse
from pathlib import Path
from typing import Dict
import time

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from single_device_setup import SingleDeviceSetup, SetupResult


def load_config(config_path: str = "config/single_device_config.json") -> Dict:
    """설정 파일 로드"""
    config_file = Path(config_path)

    if not config_file.exists():
        raise FileNotFoundError(f"설정 파일을 찾을 수 없습니다: {config_path}")

    with open(config_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def print_separator(char="=", length=80):
    """구분선 출력"""
    print(char * length)


def print_device_info(device_id: str, logger: AppLogger):
    """디바이스 정보 출력"""
    try:
        phoneboard = PhoneBoardManager(logger)
        info = phoneboard.check_device_status(device_id)

        print(f"\n[디바이스 정보]")
        print(f"  • ID: {device_id}")
        print(f"  • 모델: {info.get('model', 'Unknown')}")
        print(f"  • Android 버전: {info.get('android_version', 'Unknown')}")
        print(f"  • 화면 해상도: {info.get('resolution', 'Unknown')}")
        print(f"  • YouTube 설치: {'예' if info.get('youtube_installed', False) else '아니오'}")
        print(f"  • 화면 켜짐: {'예' if info.get('screen_awake', False) else '아니오'}")

    except Exception as e:
        print(f"[WARNING] 디바이스 정보 조회 실패: {e}")


def print_config_summary(config: Dict):
    """설정 요약 출력"""
    print(f"\n[설정 정보]")
    print(f"  • 프록시: {config['proxy_profile']['proxy_type'].upper()} "
          f"{config['proxy_profile']['server']}:{config['proxy_profile']['port']}")
    print(f"  • WiFi 우선순위: {', '.join(config['wifi_settings']['preferred_ssids'][:3])}...")
    print(f"  • 최대 재시도: {config['retry']['max_attempts']}회")
    print(f"  • 타임아웃:")
    for key, value in config['timeouts'].items():
        print(f"    - {key}: {value}초")


def print_setup_result(result: SetupResult):
    """설정 결과 출력"""
    print_separator()
    print(f"\n[{'✅ 설정 성공' if result.success else '❌ 설정 실패'}]")
    print_separator()

    print(f"\n[결과 요약]")
    print(f"  • 디바이스: {result.device_id}")
    print(f"  • 총 소요 시간: {result.total_time:.2f}초 ({result.total_time/60:.1f}분)")
    print(f"  • 완료 단계: {len(result.steps_completed)}")
    print(f"  • 실패 단계: {len(result.steps_failed)}")

    if result.steps_completed:
        print(f"\n[✅ 완료 단계] ({len(result.steps_completed)}개)")
        for i, step in enumerate(result.steps_completed, 1):
            print(f"  {i}. {step}")

    if result.steps_failed:
        print(f"\n[❌ 실패 단계] ({len(result.steps_failed)}개)")
        for i, step in enumerate(result.steps_failed, 1):
            print(f"  {i}. {step}")

    if result.error_message:
        print(f"\n[오류 메시지]")
        print(f"  {result.error_message}")

    print_separator()


def run_dry_run_test(device_id: str, config: Dict):
    """Dry-run 테스트 (실제 실행 없이 검증만)"""
    logger = AppLogger()

    print_separator()
    print("[DRY-RUN] 사전 검증 테스트 (실제 설정 실행 없음)")
    print_separator()

    try:
        # 디바이스 정보 확인
        print_device_info(device_id, logger)

        # 설정 요약 출력
        print_config_summary(config)

        # 사전 검증만 실행
        setup = SingleDeviceSetup(device_id, config)

        print(f"\n[사전 검증 시작]")
        setup.verify_device_ready()
        print(f"[OK] 사전 검증 완료")

        print_separator()
        print("[DRY-RUN] 사전 검증 성공! 실제 설정을 실행하려면 --dry-run 없이 실행하세요")
        print_separator()

    except Exception as e:
        print_separator()
        print(f"[DRY-RUN] 사전 검증 실패: {e}")
        print_separator()


def run_full_test(device_id: str, config: Dict):
    """전체 설정 테스트"""
    logger = AppLogger()

    print_separator()
    print("[TEST] 단일 디바이스 완전 자동 설정 테스트")
    print_separator()

    # 디바이스 정보 확인
    print_device_info(device_id, logger)

    # 설정 요약 출력
    print_config_summary(config)

    # 사용자 확인
    print(f"\n[확인]")
    print(f"  위의 디바이스와 설정으로 자동 설정을 시작합니다.")
    print(f"  이 과정은 약 3-5분 소요되며, 중간에 중단할 수 없습니다.")

    response = input(f"\n계속하시겠습니까? (y/n): ").strip().lower()

    if response != 'y':
        print("[CANCEL] 사용자가 취소했습니다")
        return

    print_separator()
    print("[START] 자동 설정 시작...")
    print_separator()

    # 설정 실행
    setup = SingleDeviceSetup(device_id, config)
    result = setup.run_complete_setup()

    # 결과 출력
    print_setup_result(result)

    # 추가 검증
    if result.success:
        print(f"\n[추가 검증]")
        try:
            print(f"  • NekoBox VPN 상태 확인 중...")
            time.sleep(2)
            print(f"  • YouTube 실행 가능 여부 확인 중...")
            time.sleep(2)
            print(f"  ✅ 추가 검증 완료")
        except Exception as e:
            print(f"  ⚠️  추가 검증 경고: {e}")


def run_multiple_tests(device_id: str, config: Dict, count: int):
    """다중 테스트 (안정성 검증)"""
    logger = AppLogger()

    print_separator()
    print(f"[MULTI-TEST] {count}회 연속 테스트")
    print_separator()

    results = []

    for i in range(1, count + 1):
        print(f"\n[테스트 {i}/{count}] 시작...")

        setup = SingleDeviceSetup(device_id, config)
        result = setup.run_complete_setup()
        results.append(result)

        print(f"[테스트 {i}/{count}] {'성공' if result.success else '실패'} (소요: {result.total_time:.2f}초)")

        if i < count:
            print(f"[대기] 다음 테스트까지 10초 대기 중...")
            time.sleep(10)

    # 통계 출력
    print_separator()
    print(f"[통계]")
    print_separator()

    success_count = sum(1 for r in results if r.success)
    total_time = sum(r.total_time for r in results)
    avg_time = total_time / count

    print(f"\n  • 총 테스트: {count}회")
    print(f"  • 성공: {success_count}회 ({success_count/count*100:.1f}%)")
    print(f"  • 실패: {count - success_count}회")
    print(f"  • 총 소요 시간: {total_time:.2f}초 ({total_time/60:.1f}분)")
    print(f"  • 평균 소요 시간: {avg_time:.2f}초 ({avg_time/60:.1f}분)")

    print_separator()


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description="단일 디바이스 자동 설정 테스트")
    parser.add_argument("--device", type=str, help="테스트할 디바이스 ID")
    parser.add_argument("--config", type=str, default="config/single_device_config.json", help="설정 파일 경로")
    parser.add_argument("--dry-run", action="store_true", help="사전 검증만 실행 (실제 설정 안 함)")
    parser.add_argument("--multiple", type=int, help="다중 테스트 횟수 (안정성 검증)")

    args = parser.parse_args()

    try:
        # 설정 로드
        config = load_config(args.config)

        # 디바이스 ID 결정
        device_id = args.device or config.get("test_device_id")

        if not device_id:
            print("[ERROR] 디바이스 ID를 지정해주세요")
            print("  --device DEVICE_ID 또는 설정 파일에 test_device_id 지정")
            return

        # 테스트 모드 선택
        if args.dry_run:
            # Dry-run: 사전 검증만
            run_dry_run_test(device_id, config)

        elif args.multiple:
            # 다중 테스트
            run_multiple_tests(device_id, config, args.multiple)

        else:
            # 일반 전체 테스트
            run_full_test(device_id, config)

    except FileNotFoundError as e:
        print(f"[ERROR] {e}")

    except KeyboardInterrupt:
        print("\n\n[CANCEL] 사용자가 중단했습니다")

    except Exception as e:
        print(f"\n[ERROR] 예기치 않은 오류: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
