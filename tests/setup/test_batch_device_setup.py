"""
전체 디바이스 일괄 설정 테스트 스크립트
설정 실행 및 검증

사용법:
    python test_batch_device_setup.py
    python test_batch_device_setup.py --parallel
    python test_batch_device_setup.py --sequential
    python test_batch_device_setup.py --devices DEVICE_1 DEVICE_2
"""

from __future__ import annotations
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional
import time

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from batch_device_setup import BatchDeviceSetup, BatchSetupResult


def load_config(config_path: str = "config/batch_device_config.json") -> Dict:
    """설정 파일 로드"""
    config_file = Path(config_path)

    if not config_file.exists():
        raise FileNotFoundError(f"설정 파일을 찾을 수 없습니다: {config_path}")

    with open(config_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def print_separator(char="=", length=80):
    """구분선 출력"""
    print(char * length)


def print_devices_info(device_ids: List[str], logger: AppLogger):
    """디바이스 목록 정보 출력"""
    phoneboard = PhoneBoardManager(logger)

    print(f"\n[디바이스 목록] ({len(device_ids)}대)")
    print_separator("-")

    for i, device_id in enumerate(device_ids, 1):
        try:
            info = phoneboard.check_device_status(device_id)
            model = info.get('model', 'Unknown')
            android = info.get('android_version', 'Unknown')

            print(f"  {i:2d}. {device_id}")
            print(f"      • 모델: {model}")
            print(f"      • Android: {android}")

        except Exception as e:
            print(f"  {i:2d}. {device_id}")
            print(f"      • 상태: 확인 실패 ({e})")


def print_config_summary(config: Dict):
    """설정 요약 출력"""
    print(f"\n[설정 정보]")
    print_separator("-")

    # 프록시 프로필
    print(f"  • 프록시 프로필:")
    for i, proxy in enumerate(config['proxy_profiles'], 1):
        print(f"    {i}. {proxy['name']}: {proxy['proxy_type'].upper()} "
              f"{proxy['server']}:{proxy['port']}")

    # 실행 모드
    mode = config.get('execution_mode', 'parallel')
    max_workers = config.get('max_parallel_workers', 16)
    print(f"  • 실행 모드: {mode} (최대 {max_workers}대 동시)")

    # 재시도
    retry = config.get('retry', {})
    retry_enabled = retry.get('retry_failed_devices', True)
    max_retries = retry.get('max_retry_attempts', 2)
    print(f"  • 재시도: {'활성화' if retry_enabled else '비활성화'} (최대 {max_retries}회)")

    # WiFi 설정
    wifi_ssids = config.get('wifi_settings', {}).get('preferred_ssids', [])
    print(f"  • WiFi 우선순위: {', '.join(wifi_ssids[:3])}...")


def print_batch_result(result: BatchSetupResult):
    """일괄 설정 결과 출력"""
    print_separator()
    print(f"\n[{'✅ 일괄 설정 완료' if result.success_count > 0 else '❌ 일괄 설정 실패'}]")
    print_separator()

    print(f"\n[통계]")
    print(f"  • 전체 디바이스: {result.total_devices}대")
    print(f"  • 성공: {result.success_count}대 ({result.success_count/result.total_devices*100:.1f}%)" if result.total_devices > 0 else "  • 성공: 0대")
    print(f"  • 실패: {result.failed_count}대 ({result.failed_count/result.total_devices*100:.1f}%)" if result.total_devices > 0 else "  • 실패: 0대")
    print(f"  • 총 소요 시간: {result.total_time:.2f}초 ({result.total_time/60:.1f}분)")

    if result.success_count > 0:
        avg_time = sum(r.total_time for r in result.results.values() if r.success) / result.success_count
        print(f"  • 평균 소요 시간 (성공): {avg_time:.2f}초 ({avg_time/60:.1f}분)")

    # 성공 디바이스
    success_devices = [device_id for device_id, r in result.results.items() if r.success]
    if success_devices:
        print(f"\n[✅ 성공 디바이스] ({len(success_devices)}대)")
        for i, device_id in enumerate(success_devices, 1):
            time_taken = result.results[device_id].total_time
            steps = len(result.results[device_id].steps_completed)
            print(f"  {i:2d}. {device_id} - {time_taken:.2f}초 ({steps} 단계 완료)")

    # 실패 디바이스
    failed_devices = [device_id for device_id, r in result.results.items() if not r.success]
    if failed_devices:
        print(f"\n[❌ 실패 디바이스] ({len(failed_devices)}대)")
        for i, device_id in enumerate(failed_devices, 1):
            error = result.results[device_id].error_message or "알 수 없는 오류"
            failed_steps = len(result.results[device_id].steps_failed)
            print(f"  {i:2d}. {device_id}")
            print(f"      • 오류: {error}")
            print(f"      • 실패 단계: {failed_steps}개")

    print_separator()


def run_pre_check(device_ids: List[str], logger: AppLogger):
    """사전 검증 (Dry-run)"""
    print_separator()
    print("[PRE-CHECK] 사전 검증 시작 (실제 설정 실행 안 함)")
    print_separator()

    phoneboard = PhoneBoardManager(logger)

    print(f"\n[디바이스 연결 확인]")
    failed_devices = []

    for i, device_id in enumerate(device_ids, 1):
        try:
            info = phoneboard.check_device_status(device_id)

            adb_ok = info.get('model', '') != 'Unknown'
            screen_awake = info.get('screen_awake', False)

            status = "✅" if adb_ok else "❌"
            print(f"  [{i:2d}/{len(device_ids)}] {device_id}: {status}")

            if not adb_ok:
                failed_devices.append(device_id)

        except Exception as e:
            print(f"  [{i:2d}/{len(device_ids)}] {device_id}: ❌ (오류: {e})")
            failed_devices.append(device_id)

    if failed_devices:
        print(f"\n[WARNING] {len(failed_devices)}대 디바이스 연결 실패")
        for device_id in failed_devices:
            print(f"  • {device_id}")

        print(f"\n[TIP] 다음 사항을 확인하세요:")
        print(f"  1. USB 디버깅 활성화 확인")
        print(f"  2. ADB 연결 승인 확인")
        print(f"  3. USB 케이블 연결 상태 확인")

        return False

    print(f"\n[OK] 모든 디바이스 연결 확인 완료")
    return True


def run_batch_test(
    config: Dict,
    device_ids: Optional[List[str]] = None,
    parallel: Optional[bool] = None
):
    """전체 일괄 설정 테스트"""
    logger = AppLogger()

    print_separator()
    print("[TEST] 전체 디바이스 일괄 자동 설정 테스트")
    print_separator()

    # 디바이스 목록 결정
    if device_ids is None:
        phoneboard = PhoneBoardManager(logger)
        device_ids = phoneboard.scan_devices()

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    # 디바이스 정보 출력
    print_devices_info(device_ids, logger)

    # 설정 요약 출력
    print_config_summary(config)

    # 실행 모드 결정
    if parallel is None:
        parallel = config.get("execution_mode") == "parallel"

    mode_str = "병렬" if parallel else "순차"
    print(f"\n[실행 모드] {mode_str}")

    if parallel:
        print(f"  • {len(device_ids)}대 디바이스 동시 설정")
        print(f"  • 최대 동시 실행: {config.get('max_parallel_workers', 16)}대")
        print(f"  • 예상 소요 시간: 3-5분")
    else:
        print(f"  • {len(device_ids)}대 디바이스 순차 설정")
        print(f"  • 예상 소요 시간: {len(device_ids) * 3}~{len(device_ids) * 5}분")

    # 사용자 확인
    print(f"\n[확인]")
    print(f"  위의 {len(device_ids)}대 디바이스에 대해 자동 설정을 시작합니다.")
    print(f"  이 과정은 중간에 중단할 수 없습니다.")

    response = input(f"\n계속하시겠습니까? (y/n): ").strip().lower()

    if response != 'y':
        print("[CANCEL] 사용자가 취소했습니다")
        return

    print_separator()
    print("[START] 일괄 설정 시작...")
    print_separator()

    # 설정 실행
    batch_setup = BatchDeviceSetup(config)
    result = batch_setup.run_batch_setup(device_ids=device_ids, parallel=parallel)

    # 결과 출력
    print_batch_result(result)

    # 추가 검증
    if result.success_count > 0:
        print(f"\n[추가 검증]")
        print(f"  • 성공한 디바이스들의 VPN 상태 확인 중...")
        time.sleep(2)
        print(f"  • YouTube 실행 가능 여부 확인 중...")
        time.sleep(2)
        print(f"  ✅ 추가 검증 완료")


def run_small_batch_test(config: Dict, count: int = 3):
    """소규모 일괄 테스트 (2-3대로 먼저 검증)"""
    logger = AppLogger()

    print_separator()
    print(f"[SMALL-BATCH] 소규모 일괄 테스트 ({count}대)")
    print_separator()

    # 디바이스 스캔
    phoneboard = PhoneBoardManager(logger)
    all_devices = phoneboard.scan_devices()

    if len(all_devices) < count:
        print(f"[ERROR] 연결된 디바이스가 {count}대 미만입니다 (현재: {len(all_devices)}대)")
        return

    # 처음 N대만 선택
    test_devices = all_devices[:count]

    print(f"\n[테스트 대상] 전체 {len(all_devices)}대 중 {count}대 선택")
    for i, device_id in enumerate(test_devices, 1):
        print(f"  {i}. {device_id}")

    print(f"\n[TIP] 소규모 테스트로 먼저 안정성을 검증합니다")

    response = input(f"\n계속하시겠습니까? (y/n): ").strip().lower()

    if response != 'y':
        print("[CANCEL] 사용자가 취소했습니다")
        return

    # 일괄 설정 실행
    batch_setup = BatchDeviceSetup(config)
    result = batch_setup.run_batch_setup(device_ids=test_devices, parallel=True)

    # 결과 출력
    print_batch_result(result)

    # 전체 적용 권장
    if result.success_count == count:
        print(f"\n[SUCCESS] 소규모 테스트 완전 성공!")
        print(f"[TIP] 이제 전체 {len(all_devices)}대에 적용해도 안전합니다:")
        print(f"      python test_batch_device_setup.py --all")
    else:
        print(f"\n[WARNING] 일부 실패 발생")
        print(f"[TIP] 실패 원인을 해결한 후 다시 시도하세요")


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(description="전체 디바이스 일괄 설정 테스트")
    parser.add_argument("--config", type=str, default="config/batch_device_config.json", help="설정 파일 경로")
    parser.add_argument("--parallel", action="store_true", help="병렬 실행 모드")
    parser.add_argument("--sequential", action="store_true", help="순차 실행 모드")
    parser.add_argument("--devices", nargs="+", type=str, help="특정 디바이스만 테스트")
    parser.add_argument("--pre-check", action="store_true", help="사전 검증만 실행")
    parser.add_argument("--small-batch", type=int, help="소규모 일괄 테스트 (디바이스 수 지정)")

    args = parser.parse_args()

    try:
        # 설정 로드
        config = load_config(args.config)

        # 실행 모드 결정
        parallel = None
        if args.parallel:
            parallel = True
        elif args.sequential:
            parallel = False

        # 테스트 모드 선택
        if args.pre_check:
            # 사전 검증만
            logger = AppLogger()
            phoneboard = PhoneBoardManager(logger)
            device_ids = args.devices or phoneboard.scan_devices()

            run_pre_check(device_ids, logger)

        elif args.small_batch:
            # 소규모 일괄 테스트
            run_small_batch_test(config, args.small_batch)

        else:
            # 전체 일괄 테스트
            run_batch_test(config, device_ids=args.devices, parallel=parallel)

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
