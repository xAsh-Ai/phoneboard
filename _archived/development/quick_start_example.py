"""
NekoBox 자동화 - 빠른 시작 예제
수집된 데이터셋으로 실제 자동화 실행
"""

import sys
from pathlib import Path

# src 디렉토리 추가
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adapters.app_logger import AppLogger
from nekobox.verified_executor import VerifiedCoordinateExecutor
import subprocess


def get_connected_devices():
    """연결된 디바이스 목록"""
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True
    )

    lines = result.stdout.strip().split('\n')[1:]
    devices = [line.split('\t')[0] for line in lines if '\tdevice' in line]
    return devices


def example_single_profile():
    """예제 1: 단일 프로필 생성"""
    print("\n" + "="*60)
    print("  예제 1: 단일 프로필 자동 생성")
    print("="*60 + "\n")

    # 디바이스 선택
    devices = get_connected_devices()
    if not devices:
        print("❌ 연결된 디바이스가 없습니다!")
        return

    device_id = devices[0]
    print(f"📱 디바이스: {device_id}")

    # 프로필 정보
    profile = {
        'server': '211.254.24.43',
        'port': '4020',
        'username': 'nicegolf',
        'password': '1234'
    }

    print(f"\n🔧 프로필 설정:")
    print(f"  서버: {profile['server']}")
    print(f"  포트: {profile['port']}")
    print(f"  사용자: {profile['username']}")

    # Executor 생성
    logger = AppLogger()
    executor = VerifiedCoordinateExecutor(device_id, logger)

    # 데이터셋 로드
    print(f"\n📂 데이터셋 로드 중...")
    dataset_version = 'version_1'  # 수집한 버전 이름
    dataset = executor.load_dataset(dataset_version)

    if not dataset:
        print(f"❌ 데이터셋을 찾을 수 없습니다: {dataset_version}")
        print(f"   먼저 'python easy_collect.py'로 데이터를 수집하세요")
        return

    print(f"✓ 데이터셋 로드 완료: {len(dataset['workflow'])}개 단계")

    # NekoBox 앱 실행
    print(f"\n🚀 NekoBox 앱 실행...")
    subprocess.run(
        ["adb", "-s", device_id, "shell", "am", "start", "-n", "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"],
        capture_output=True
    )

    import time
    time.sleep(2)

    # 워크플로우 실행
    print(f"\n⚙️  프로필 생성 시작...")
    success = executor.execute_workflow(dataset, profile)

    # 결과
    print(f"\n" + "="*60)
    if success:
        print("✅ 프로필 생성 성공!")
        print(f"📊 체크포인트: {len(executor.checkpoints)}개")
        print(f"⏱️  실행 시간: {executor.checkpoints[-1]['timestamp'] if executor.checkpoints else 'N/A'}")
    else:
        print("❌ 프로필 생성 실패")
        print(f"📊 완료된 단계: {len(executor.checkpoints)}개")
        print(f"🔍 스크린샷 확인: screenshots/ 디렉토리")
    print("="*60 + "\n")


def example_multiple_profiles():
    """예제 2: 여러 프로필 생성"""
    print("\n" + "="*60)
    print("  예제 2: 여러 프로필 자동 생성")
    print("="*60 + "\n")

    # 디바이스 선택
    devices = get_connected_devices()
    if not devices:
        print("❌ 연결된 디바이스가 없습니다!")
        return

    device_id = devices[0]
    print(f"📱 디바이스: {device_id}")

    # 여러 프로필 정보
    profiles = [
        {
            'name': 'Proxy 1',
            'server': '211.254.24.43',
            'port': '4020',
            'username': 'nicegolf',
            'password': '1234'
        },
        {
            'name': 'Proxy 2',
            'server': '211.254.24.120',
            'port': '4020',
            'username': 'nicegolf',
            'password': '1234'
        },
        {
            'name': 'Proxy 3',
            'server': '211.254.26.175',
            'port': '5075',
            'username': 'nicegolf',
            'password': '1234'
        }
    ]

    print(f"\n🔧 {len(profiles)}개 프로필 생성 예정")

    # Executor 생성
    logger = AppLogger()
    executor = VerifiedCoordinateExecutor(device_id, logger)

    # 데이터셋 로드
    dataset_version = 'version_1'
    dataset = executor.load_dataset(dataset_version)

    if not dataset:
        print(f"❌ 데이터셋을 찾을 수 없습니다: {dataset_version}")
        return

    # NekoBox 앱 실행
    print(f"\n🚀 NekoBox 앱 실행...")
    subprocess.run(
        ["adb", "-s", device_id, "shell", "am", "start", "-n", "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"],
        capture_output=True
    )

    import time
    time.sleep(2)

    # 각 프로필 생성
    results = []
    for i, profile in enumerate(profiles, 1):
        print(f"\n{'='*60}")
        print(f"  프로필 {i}/{len(profiles)}: {profile['name']}")
        print(f"{'='*60}")

        print(f"⚙️  생성 중...")
        success = executor.execute_workflow(dataset, profile)

        results.append({
            'name': profile['name'],
            'success': success
        })

        if success:
            print(f"✅ {profile['name']} 생성 완료")
        else:
            print(f"❌ {profile['name']} 생성 실패")

        # 다음 프로필로 이동하기 전 대기
        if i < len(profiles):
            print(f"\n⏳ 다음 프로필 준비 중...")
            time.sleep(2)

    # 전체 결과
    print(f"\n" + "="*60)
    print("  전체 결과")
    print("="*60)

    success_count = sum(1 for r in results if r['success'])
    print(f"\n성공: {success_count}/{len(profiles)}")

    for result in results:
        status = "✅" if result['success'] else "❌"
        print(f"  {status} {result['name']}")

    print()


def example_with_error_recovery():
    """예제 3: 에러 복구 기능"""
    print("\n" + "="*60)
    print("  예제 3: 에러 복구 기능 시연")
    print("="*60 + "\n")

    print("이 예제는 자동화 중 에러가 발생했을 때")
    print("자동으로 복구하는 과정을 보여줍니다.\n")

    # 디바이스 선택
    devices = get_connected_devices()
    if not devices:
        print("❌ 연결된 디바이스가 없습니다!")
        return

    device_id = devices[0]
    print(f"📱 디바이스: {device_id}")

    # 프로필 정보
    profile = {
        'server': '211.254.24.43',
        'port': '4020',
        'username': 'nicegolf',
        'password': '1234'
    }

    # Executor 생성 (verbose 모드)
    logger = AppLogger()
    executor = VerifiedCoordinateExecutor(device_id, logger)

    # 데이터셋 로드
    dataset_version = 'version_1'
    dataset = executor.load_dataset(dataset_version)

    if not dataset:
        print(f"❌ 데이터셋을 찾을 수 없습니다: {dataset_version}")
        return

    print(f"\n🔍 복구 메커니즘:")
    print(f"  • 각 단계마다 3단계 검증 (Pre → Target → Post)")
    print(f"  • 실패 시 최대 2회 재시도")
    print(f"  • 체크포인트 저장으로 진행 상황 추적")
    print(f"  • 각 실패 시점에 스크린샷 저장\n")

    input("준비되면 Enter를 누르세요...")

    # NekoBox 앱 실행
    print(f"\n🚀 NekoBox 앱 실행...")
    subprocess.run(
        ["adb", "-s", device_id, "shell", "am", "start", "-n", "moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity"],
        capture_output=True
    )

    import time
    time.sleep(2)

    # 워크플로우 실행
    print(f"\n⚙️  워크플로우 실행 중...\n")
    success = executor.execute_workflow(dataset, profile)

    # 상세 결과
    print(f"\n" + "="*60)
    print("  상세 결과")
    print("="*60)

    print(f"\n최종 상태: {'✅ 성공' if success else '❌ 실패'}")
    print(f"\n완료된 체크포인트:")
    for cp in executor.checkpoints:
        print(f"  ✓ Step {cp['step']}: {cp['step_name']}")

    print(f"\n📁 디버그 파일:")
    print(f"  • 스크린샷: screenshots/ 디렉토리")
    print(f"  • UI 덤프: coordinate_snapshots/ 디렉토리")
    print()


def main():
    """메인 메뉴"""
    print("\n" + "="*60)
    print("  🎯 NekoBox 자동화 - 빠른 시작 예제")
    print("="*60 + "\n")

    print("예제 선택:")
    print("  [1] 단일 프로필 생성")
    print("  [2] 여러 프로필 생성")
    print("  [3] 에러 복구 기능 시연")
    print("  [0] 종료")

    try:
        choice = int(input("\n선택: ").strip())

        if choice == 1:
            example_single_profile()
        elif choice == 2:
            example_multiple_profiles()
        elif choice == 3:
            example_with_error_recovery()
        elif choice == 0:
            print("종료합니다.")
        else:
            print("❌ 잘못된 선택")

    except ValueError:
        print("❌ 숫자를 입력하세요")
    except KeyboardInterrupt:
        print("\n\n⚠️  사용자가 중단했습니다")
    except Exception as e:
        print(f"\n❌ 에러 발생: {e}")


if __name__ == "__main__":
    main()
