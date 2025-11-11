"""
NekoBox 검증된 자동화 시스템 테스트
3중 검증으로 불확실성 제거된 좌표 기반 자동화 테스트
"""

import sys
import subprocess
import time
from pathlib import Path
from typing import List, Dict

# src 디렉토리 추가
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adapters.app_logger import AppLogger
from nekobox.verified_executor import VerifiedCoordinateExecutor
from nekobox.ui_strategies import ProxyProfile


class VerifiedAutomationTester:
    """검증된 자동화 테스터"""

    def __init__(self):
        self.logger = AppLogger()

    def get_connected_devices(self) -> List[str]:
        """연결된 디바이스 목록"""
        try:
            result = subprocess.run(
                ["adb", "devices"],
                capture_output=True,
                text=True,
                timeout=10
            )

            devices = []
            lines = result.stdout.strip().split('\n')[1:]

            for line in lines:
                if '\tdevice' in line:
                    device_id = line.split('\t')[0]
                    devices.append(device_id)

            return devices

        except Exception as e:
            self.logger.error(f"디바이스 목록 조회 실패: {e}")
            return []

    def test_single_device(
        self,
        device_id: str,
        dataset_version: str,
        profile: ProxyProfile
    ) -> Dict:
        """단일 디바이스 테스트"""
        try:
            print(f"\n{'='*60}")
            print(f"디바이스: {device_id}")
            print(f"{'='*60}")

            executor = VerifiedCoordinateExecutor(device_id, self.logger)

            # 데이터셋 로드
            print(f"\n[1/3] 데이터셋 로드 중...")
            dataset = executor.load_dataset(dataset_version)

            if not dataset:
                print(f"[ERROR] 데이터셋 로드 실패")
                return {
                    'device_id': device_id,
                    'success': False,
                    'error': 'Dataset load failed'
                }

            print(f"[OK] 데이터셋 로드 완료: {len(dataset.get('workflow', []))}개 스텝")

            # NekoBox 실행
            print(f"\n[2/3] NekoBox 실행 중...")
            subprocess.run(
                ["adb", "-s", device_id, "shell", "am", "start", "-n",
                 "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"],
                capture_output=True,
                timeout=10
            )
            time.sleep(3)
            print(f"[OK] NekoBox 실행됨")

            # 워크플로우 실행
            print(f"\n[3/3] 워크플로우 실행 중...")
            start_time = time.time()
            success = executor.execute_workflow(dataset, profile)
            elapsed = time.time() - start_time

            result = {
                'device_id': device_id,
                'success': success,
                'elapsed_seconds': elapsed,
                'checkpoints': len(executor.checkpoints),
                'error': None if success else 'Workflow failed'
            }

            if success:
                print(f"\n✓ 테스트 성공!")
                print(f"  소요 시간: {elapsed:.1f}초")
                print(f"  체크포인트: {len(executor.checkpoints)}개")
            else:
                print(f"\n✗ 테스트 실패")
                print(f"  소요 시간: {elapsed:.1f}초")

            return result

        except Exception as e:
            self.logger.error(f"테스트 실패: {e}")
            return {
                'device_id': device_id,
                'success': False,
                'error': str(e)
            }

    def test_all_devices(
        self,
        device_ids: List[str],
        dataset_version: str,
        profile: ProxyProfile
    ) -> List[Dict]:
        """모든 디바이스 테스트"""
        print("="*80)
        print("NekoBox 검증된 자동화 시스템 - 대량 테스트")
        print("="*80)
        print(f"\n총 {len(device_ids)}대 디바이스 테스트")
        print(f"데이터셋: {dataset_version}")
        print(f"프로필: {profile.name}")
        print()

        results = []

        for i, device_id in enumerate(device_ids, 1):
            print(f"\n[{i}/{len(device_ids)}] {device_id} 테스트 중...")

            result = self.test_single_device(device_id, dataset_version, profile)
            results.append(result)

            # 다음 디바이스로 넘어가기 전 대기
            if i < len(device_ids):
                time.sleep(2)

        return results

    def print_summary(self, results: List[Dict]):
        """결과 요약"""
        print("\n" + "="*80)
        print("테스트 결과 요약")
        print("="*80)

        total = len(results)
        success_count = sum(1 for r in results if r['success'])
        fail_count = total - success_count

        print(f"\n전체 통계:")
        print(f"  총 디바이스: {total}대")
        print(f"  성공: {success_count}대 ({success_count/total*100:.1f}%)")
        print(f"  실패: {fail_count}대 ({fail_count/total*100:.1f}%)")

        if success_count > 0:
            avg_time = sum(r.get('elapsed_seconds', 0) for r in results if r['success']) / success_count
            print(f"  평균 소요 시간: {avg_time:.1f}초")

        if fail_count > 0:
            print(f"\n실패한 디바이스:")
            for result in results:
                if not result['success']:
                    print(f"  - {result['device_id']}: {result.get('error', 'Unknown error')}")

        print()


def main():
    """메인 실행 함수"""
    tester = VerifiedAutomationTester()

    # 디바이스 목록
    device_ids = tester.get_connected_devices()

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        return

    print(f"[DEVICES] {len(device_ids)}대 디바이스 발견:")
    for i, device_id in enumerate(device_ids, 1):
        print(f"  [{i}] {device_id}")

    # 데이터셋 선택
    dataset_dir = Path("coordinate_datasets")
    dataset_files = list(dataset_dir.glob("version_*.json"))

    if not dataset_files:
        print("\n[ERROR] 데이터셋 파일이 없습니다!")
        print("먼저 collect_verified_coordinates.py를 실행하여 데이터셋을 수집하세요.")
        return

    print(f"\n[DATASETS] {len(dataset_files)}개 데이터셋 발견:")
    for i, dataset_file in enumerate(dataset_files, 1):
        print(f"  [{i}] {dataset_file.stem}")

    # 데이터셋 선택
    if len(dataset_files) == 1:
        dataset_version = dataset_files[0].stem
        print(f"\n[SELECT] 사용: {dataset_version}")
    else:
        try:
            idx = int(input("\n데이터셋 선택: ").strip()) - 1
            dataset_version = dataset_files[idx].stem
        except:
            print("[ERROR] 잘못된 선택")
            return

    # 프로필 정보 입력
    print("\n[PROFILE] 프록시 프로필 정보:")
    profile_name = input("  이름 (기본: TestProfile): ").strip() or "TestProfile"
    proxy_type = input("  타입 (socks/http, 기본: socks): ").strip().lower() or "socks"
    server = input("  서버 IP: ").strip()
    port = input("  포트 (기본: 1080): ").strip() or "1080"
    username = input("  사용자명 (선택): ").strip() or None
    password = input("  비밀번호 (선택): ").strip() or None

    if not server:
        print("[ERROR] 서버 IP는 필수입니다!")
        return

    profile = ProxyProfile(
        name=profile_name,
        proxy_type=proxy_type,
        server=server,
        port=int(port),
        username=username,
        password=password
    )

    print(f"\n[PROFILE] 프로필 정보:")
    print(f"  이름: {profile.name}")
    print(f"  타입: {profile.proxy_type}")
    print(f"  서버: {profile.server}:{profile.port}")
    if profile.username:
        print(f"  인증: {profile.username}:****")

    # 테스트 모드 선택
    print("\n[MODE] 테스트 모드:")
    print("  [1] 단일 디바이스")
    print("  [2] 모든 디바이스")
    mode = input("\n선택: ").strip()

    if mode == "1":
        # 단일 디바이스
        if len(device_ids) == 1:
            device_id = device_ids[0]
        else:
            try:
                idx = int(input("\n디바이스 선택: ").strip()) - 1
                device_id = device_ids[idx]
            except:
                print("[ERROR] 잘못된 선택")
                return

        result = tester.test_single_device(device_id, dataset_version, profile)
        tester.print_summary([result])

    elif mode == "2":
        # 모든 디바이스
        print("\n[WARNING] 모든 디바이스에서 실제 프로필을 생성합니다.")
        confirm = input("계속하시겠습니까? (y/n): ").strip().lower()

        if confirm != 'y':
            print("\n테스트 취소됨")
            return

        results = tester.test_all_devices(device_ids, dataset_version, profile)
        tester.print_summary(results)

    else:
        print("[ERROR] 잘못된 선택")
        return

    print("\n테스트 완료!")


if __name__ == "__main__":
    main()
