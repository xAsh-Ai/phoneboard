"""
전체 디바이스 일괄 자동 설정 시스템
Phase 1에서 검증된 single_device_setup을 활용하여 16대 전체에 적용

사용법:
    python batch_device_setup.py --parallel
    python batch_device_setup.py --sequential
    python batch_device_setup.py --devices DEVICE_1 DEVICE_2 DEVICE_3
"""

from __future__ import annotations
import time
import json
import concurrent.futures
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
import argparse

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from single_device_setup import SingleDeviceSetup, SetupResult


@dataclass
class BatchSetupResult:
    """일괄 설정 결과 데이터 클래스"""
    total_devices: int
    success_count: int
    failed_count: int
    total_time: float
    results: Dict[str, SetupResult]


class BatchDeviceSetup:
    """전체 디바이스 일괄 자동 설정 시스템"""

    def __init__(self, config: Dict):
        self.config = config
        self.logger = AppLogger()
        self.phoneboard = PhoneBoardManager(self.logger)

        # 프록시 프로필 리스트
        self.proxy_configs = config.get("proxy_profiles", [])

        # 실행 모드
        self.execution_mode = config.get("execution_mode", "parallel")
        self.max_workers = config.get("max_parallel_workers", 16)
        self.stagger_delay = config.get("stagger_delay_seconds", 2)

        # 재시도 설정
        self.retry_config = config.get("retry", {})

    def run_batch_setup(
        self,
        device_ids: Optional[List[str]] = None,
        parallel: Optional[bool] = None
    ) -> BatchSetupResult:
        """전체 디바이스 일괄 설정 실행"""
        try:
            self.logger.info("=" * 80)
            self.logger.info("[START] 전체 디바이스 일괄 자동 설정 시작")
            self.logger.info("=" * 80)

            start_time = time.time()

            # 디바이스 목록 결정
            if device_ids is None:
                device_ids = self.phoneboard.scan_devices()

            if not device_ids:
                self.logger.error("[ERROR] 연결된 디바이스가 없습니다!")
                return BatchSetupResult(0, 0, 0, 0.0, {})

            self.logger.info(f"[DEVICES] {len(device_ids)}대 디바이스 발견")
            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"  [{i}] {device_id}")

            # 실행 모드 결정
            if parallel is None:
                parallel = self.execution_mode == "parallel"

            mode_str = "병렬" if parallel else "순차"
            self.logger.info(f"[MODE] {mode_str} 실행 모드")

            # 실행
            if parallel:
                results = self._run_parallel(device_ids)
            else:
                results = self._run_sequential(device_ids)

            # 재시도 처리
            if self.retry_config.get("retry_failed_devices", True):
                results = self._retry_failed_devices(results, parallel)

            # 통계 계산
            success_count = sum(1 for r in results.values() if r.success)
            failed_count = len(results) - success_count
            total_time = time.time() - start_time

            # 결과 요약
            self.logger.info("=" * 80)
            self.logger.info(f"[COMPLETE] 일괄 설정 완료")
            self.logger.info(f"[STATS] 성공: {success_count}/{len(device_ids)}, 실패: {failed_count}/{len(device_ids)}")
            self.logger.info(f"[TIME] 총 소요 시간: {total_time:.2f}초 ({total_time/60:.1f}분)")
            self.logger.info("=" * 80)

            return BatchSetupResult(
                total_devices=len(device_ids),
                success_count=success_count,
                failed_count=failed_count,
                total_time=total_time,
                results=results
            )

        except Exception as e:
            self.logger.error(f"[ERROR] 일괄 설정 실패: {e}")
            return BatchSetupResult(0, 0, 0, 0.0, {})

    def _run_parallel(self, device_ids: List[str]) -> Dict[str, SetupResult]:
        """병렬 실행 (동시에 여러 디바이스 설정)"""
        self.logger.info(f"[PARALLEL] {len(device_ids)}대 디바이스 병렬 실행 시작")
        self.logger.info(f"[WORKERS] 최대 동시 실행: {self.max_workers}대")

        results = {}

        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 각 디바이스에 대한 Future 객체 생성
            future_to_device = {}

            for i, device_id in enumerate(device_ids):
                # 프록시 할당
                proxy_config = self._get_proxy_for_device(device_id, i)

                # Stagger: 디바이스 간 시간 간격 두기
                if i > 0 and self.stagger_delay > 0:
                    time.sleep(self.stagger_delay)

                # Future 생성
                future = executor.submit(
                    self._setup_single_device,
                    device_id,
                    proxy_config,
                    i + 1,
                    len(device_ids)
                )

                future_to_device[future] = device_id

            # 결과 수집
            for future in concurrent.futures.as_completed(future_to_device):
                device_id = future_to_device[future]

                try:
                    result = future.result()
                    results[device_id] = result

                    status = "✅ 성공" if result.success else "❌ 실패"
                    self.logger.info(f"[{status}] {device_id} - {result.total_time:.2f}초")

                except Exception as e:
                    self.logger.error(f"[ERROR] {device_id} 예외 발생: {e}")

                    # 실패 결과 생성
                    results[device_id] = SetupResult(
                        success=False,
                        device_id=device_id,
                        total_time=0.0,
                        steps_completed=[],
                        steps_failed=["예외 발생"],
                        error_message=str(e)
                    )

        return results

    def _run_sequential(self, device_ids: List[str]) -> Dict[str, SetupResult]:
        """순차 실행 (안정성 우선)"""
        self.logger.info(f"[SEQUENTIAL] {len(device_ids)}대 디바이스 순차 실행 시작")

        results = {}

        for i, device_id in enumerate(device_ids):
            self.logger.info(f"\n[{i+1}/{len(device_ids)}] {device_id} 설정 시작...")

            # 프록시 할당
            proxy_config = self._get_proxy_for_device(device_id, i)

            # 설정 실행
            result = self._setup_single_device(device_id, proxy_config, i + 1, len(device_ids))
            results[device_id] = result

            status = "✅ 성공" if result.success else "❌ 실패"
            self.logger.info(f"[{i+1}/{len(device_ids)}] {device_id} - {status} ({result.total_time:.2f}초)")

            # 디바이스 간 간격
            if i < len(device_ids) - 1:
                time.sleep(self.stagger_delay)

        return results

    def _setup_single_device(
        self,
        device_id: str,
        proxy_config: Dict,
        current_idx: int,
        total_count: int
    ) -> SetupResult:
        """단일 디바이스 설정 (Phase 1의 SingleDeviceSetup 재사용)"""
        try:
            self.logger.info(f"[{current_idx}/{total_count}] {device_id} 설정 시작")

            # SingleDeviceSetup의 config 포맷으로 변환
            device_config = self._build_device_config(proxy_config)

            # 설정 실행
            setup = SingleDeviceSetup(device_id, device_config)
            result = setup.run_complete_setup()

            return result

        except Exception as e:
            self.logger.error(f"[ERROR] {device_id} 설정 실패: {e}")

            return SetupResult(
                success=False,
                device_id=device_id,
                total_time=0.0,
                steps_completed=[],
                steps_failed=["설정 실행 실패"],
                error_message=str(e)
            )

    def _retry_failed_devices(
        self,
        results: Dict[str, SetupResult],
        parallel: bool
    ) -> Dict[str, SetupResult]:
        """실패한 디바이스 재시도"""
        failed_devices = [device_id for device_id, result in results.items() if not result.success]

        if not failed_devices:
            return results

        max_retries = self.retry_config.get("max_retry_attempts", 2)

        self.logger.info(f"\n[RETRY] {len(failed_devices)}대 실패 디바이스 재시도 ({max_retries}회)")

        for attempt in range(1, max_retries + 1):
            self.logger.info(f"\n[RETRY {attempt}/{max_retries}] 재시도 시작...")

            # 재시도 실행
            if parallel:
                retry_results = self._run_parallel(failed_devices)
            else:
                retry_results = self._run_sequential(failed_devices)

            # 결과 병합
            for device_id, retry_result in retry_results.items():
                if retry_result.success:
                    self.logger.info(f"[OK] {device_id} 재시도 성공!")
                    results[device_id] = retry_result
                    failed_devices.remove(device_id)

            # 모두 성공하면 중단
            if not failed_devices:
                self.logger.info(f"[OK] 모든 디바이스 재시도 성공!")
                break

            # 다음 재시도 전 대기
            if attempt < max_retries and failed_devices:
                wait_time = 10
                self.logger.info(f"[WAIT] {wait_time}초 대기 후 다음 재시도...")
                time.sleep(wait_time)

        if failed_devices:
            self.logger.warning(f"[WARNING] {len(failed_devices)}대 디바이스 최종 실패")

        return results

    def _get_proxy_for_device(self, device_id: str, index: int) -> Dict:
        """디바이스별 프록시 할당 (로드밸런싱)"""
        if not self.proxy_configs:
            raise Exception("프록시 프로필이 설정되지 않았습니다")

        # Round-robin 방식으로 프록시 할당
        proxy_index = index % len(self.proxy_configs)
        proxy = self.proxy_configs[proxy_index]

        self.logger.debug(f"[PROXY] {device_id} -> {proxy['name']} ({proxy['server']}:{proxy['port']})")

        return proxy

    def _build_device_config(self, proxy_config: Dict) -> Dict:
        """SingleDeviceSetup용 설정 빌드"""
        return {
            "proxy_profile": proxy_config,
            "wifi_settings": self.config.get("wifi_settings", {}),
            "nekobox_settings": self.config.get("nekobox_settings", {}),
            "youtube_settings": self.config.get("youtube_settings", {}),
            "timeouts": self.config.get("timeouts", {}),
            "retry": self.config.get("retry", {}),
            "logging": self.config.get("logging", {})
        }

    def get_setup_summary(self, result: BatchSetupResult) -> str:
        """설정 결과 요약 문자열 생성"""
        lines = []

        lines.append("=" * 80)
        lines.append("전체 디바이스 일괄 설정 결과")
        lines.append("=" * 80)

        lines.append(f"\n[통계]")
        lines.append(f"  • 전체 디바이스: {result.total_devices}대")
        lines.append(f"  • 성공: {result.success_count}대 ({result.success_count/result.total_devices*100:.1f}%)")
        lines.append(f"  • 실패: {result.failed_count}대 ({result.failed_count/result.total_devices*100:.1f}%)")
        lines.append(f"  • 총 소요 시간: {result.total_time:.2f}초 ({result.total_time/60:.1f}분)")

        if result.success_count > 0:
            avg_time = sum(r.total_time for r in result.results.values() if r.success) / result.success_count
            lines.append(f"  • 평균 소요 시간 (성공): {avg_time:.2f}초 ({avg_time/60:.1f}분)")

        # 성공 디바이스 목록
        success_devices = [device_id for device_id, r in result.results.items() if r.success]
        if success_devices:
            lines.append(f"\n[✅ 성공 디바이스] ({len(success_devices)}대)")
            for i, device_id in enumerate(success_devices, 1):
                time_taken = result.results[device_id].total_time
                lines.append(f"  {i}. {device_id} - {time_taken:.2f}초")

        # 실패 디바이스 목록
        failed_devices = [device_id for device_id, r in result.results.items() if not r.success]
        if failed_devices:
            lines.append(f"\n[❌ 실패 디바이스] ({len(failed_devices)}대)")
            for i, device_id in enumerate(failed_devices, 1):
                error = result.results[device_id].error_message or "알 수 없는 오류"
                lines.append(f"  {i}. {device_id} - {error}")

        lines.append("=" * 80)

        return "\n".join(lines)


def main():
    """메인 실행 함수"""
    parser = argparse.ArgumentParser(description="전체 디바이스 일괄 자동 설정")
    parser.add_argument("--config", type=str, default="config/batch_device_config.json", help="설정 파일 경로")
    parser.add_argument("--parallel", action="store_true", help="병렬 실행 모드")
    parser.add_argument("--sequential", action="store_true", help="순차 실행 모드")
    parser.add_argument("--devices", nargs="+", type=str, help="특정 디바이스만 설정 (디바이스 ID 리스트)")

    args = parser.parse_args()

    try:
        # 설정 파일 로드
        config_path = Path(args.config)
        if not config_path.exists():
            print(f"[ERROR] 설정 파일을 찾을 수 없습니다: {config_path}")
            return

        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        print(f"\n{'='*80}")
        print(f"전체 디바이스 일괄 자동 설정 시스템")
        print(f"{'='*80}")
        print(f"설정 파일: {config_path}")

        # 실행 모드 결정
        parallel = None
        if args.parallel:
            parallel = True
            print(f"실행 모드: 병렬 (최대 {config.get('max_parallel_workers', 16)}대 동시)")
        elif args.sequential:
            parallel = False
            print(f"실행 모드: 순차")
        else:
            parallel = config.get("execution_mode") == "parallel"
            print(f"실행 모드: {config.get('execution_mode')} (설정 파일)")

        # 디바이스 목록
        if args.devices:
            print(f"대상 디바이스: {len(args.devices)}대 (지정)")
        else:
            print(f"대상 디바이스: 자동 스캔 (모든 연결된 디바이스)")

        print(f"{'='*80}\n")

        # 설정 실행
        batch_setup = BatchDeviceSetup(config)
        result = batch_setup.run_batch_setup(device_ids=args.devices, parallel=parallel)

        # 결과 요약 출력
        summary = batch_setup.get_setup_summary(result)
        print(f"\n{summary}")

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
