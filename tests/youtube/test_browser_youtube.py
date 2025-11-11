"""
브라우저 기반 YouTube 자동화 테스트
실제 디바이스에서 로그인 및 댓글 작성 테스트
"""

import sys
import io
from pathlib import Path

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.youtube.browser_youtube_automation import BrowserYouTubeAutomation
from src.youtube.account_manager import AccountManager, GoogleAccount
from src.adapters.app_logger import AppLogger
import time


def test_single_device_login():
    """단일 디바이스 로그인 테스트"""
    logger = AppLogger()

    print("=" * 60)
    print("🧪 브라우저 기반 YouTube 로그인 테스트")
    print("=" * 60)

    # 계정 관리자 로드
    account_manager = AccountManager()

    if not account_manager.accounts:
        print("\n❌ 계정 정보가 없습니다.")
        print("💡 config/google_accounts.json 파일을 생성하거나")
        print("   환경 변수 GOOGLE_ACCOUNT_1=email:password 를 설정하세요.")
        return False

    # 첫 번째 계정 사용
    test_account = account_manager.accounts[0]
    device_id = "988919484344525849"  # 첫 번째 디바이스

    print(f"\n📱 테스트 디바이스: {device_id}")
    print(f"👤 테스트 계정: {test_account.email}")
    print()

    # 자동화 객체 생성
    automation = BrowserYouTubeAutomation(device_id, logger)

    # 1단계: Chrome 데이터 초기화 (선택사항)
    print("🧹 1단계: Chrome 데이터 초기화...")
    response = input("Chrome 데이터를 초기화할까요? (y/n): ").strip().lower()
    if response == 'y':
        automation.clear_chrome_data()
        time.sleep(2)

    # 2단계: Google 로그인
    print("\n🔐 2단계: Google 로그인 시작...")
    if automation.google_login(test_account):
        print("✅ 로그인 성공!")

        # 3단계: YouTube 비디오 열기
        print("\n🎥 3단계: YouTube 비디오 열기...")
        test_video = input("비디오 URL을 입력하세요 (Enter: 스킵): ").strip()

        if test_video:
            if automation.navigate_to_youtube_video(test_video):
                print("✅ 비디오 열기 성공!")

                # 4단계: 댓글 작성
                print("\n💬 4단계: 댓글 작성...")
                test_comment = input("댓글 내용을 입력하세요 (Enter: 스킵): ").strip()

                if test_comment:
                    if automation.post_comment_on_video(test_comment):
                        print("✅ 댓글 작성 성공!")
                        return True
                    else:
                        print("❌ 댓글 작성 실패")
                        return False
            else:
                print("❌ 비디오 열기 실패")
                return False
        else:
            print("✅ 로그인만 테스트 완료")
            return True
    else:
        print("❌ 로그인 실패")
        return False


def test_multiple_devices_login():
    """다중 디바이스 로그인 테스트"""
    logger = AppLogger()

    print("=" * 60)
    print("🧪 다중 디바이스 로그인 테스트")
    print("=" * 60)

    # 계정 관리자 로드
    account_manager = AccountManager()

    if not account_manager.accounts:
        print("\n❌ 계정 정보가 없습니다.")
        return False

    # 연결된 디바이스 확인
    import subprocess
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True
    )

    device_lines = [line for line in result.stdout.split('\n')
                   if '\tdevice' in line]
    device_ids = [line.split('\t')[0] for line in device_lines]

    print(f"\n📱 연결된 디바이스: {len(device_ids)}대")

    # 테스트할 디바이스 수 선택
    num_test_devices = min(len(device_ids), len(account_manager.accounts), 3)
    print(f"🎯 테스트 대상: {num_test_devices}대 (최대 3대)")

    success_count = 0

    for i in range(num_test_devices):
        device_id = device_ids[i]
        account = account_manager.accounts[i]

        print(f"\n{'='*60}")
        print(f"📱 디바이스 {i+1}/{num_test_devices}: {device_id}")
        print(f"👤 계정: {account.email}")
        print('='*60)

        automation = BrowserYouTubeAutomation(device_id, logger)

        # 로그인 시도
        if automation.google_login(account):
            print(f"✅ 디바이스 {i+1} 로그인 성공!")
            success_count += 1
        else:
            print(f"❌ 디바이스 {i+1} 로그인 실패")

        # 다음 디바이스 전에 대기
        if i < num_test_devices - 1:
            print("\n⏳ 다음 디바이스 준비 중...")
            time.sleep(3)

    print(f"\n{'='*60}")
    print(f"📊 테스트 결과: {success_count}/{num_test_devices}대 성공")
    print('='*60)

    return success_count == num_test_devices


def interactive_test():
    """대화형 테스트 모드"""
    print("=" * 60)
    print("🤖 브라우저 YouTube 자동화 - 대화형 테스트")
    print("=" * 60)
    print()
    print("테스트 모드 선택:")
    print("1. 단일 디바이스 로그인 테스트")
    print("2. 다중 디바이스 로그인 테스트 (최대 3대)")
    print("3. 계정 관리자 확인")
    print()

    choice = input("선택 (1-3): ").strip()

    if choice == '1':
        test_single_device_login()
    elif choice == '2':
        test_multiple_devices_login()
    elif choice == '3':
        account_manager = AccountManager()
        if account_manager.accounts:
            print(f"\n✅ 로드된 계정: {len(account_manager.accounts)}개\n")
            for i, account in enumerate(account_manager.accounts, 1):
                print(f"{i}. {account.email}")
                if account.device_id:
                    print(f"   → 디바이스: {account.device_id}")
                print()
        else:
            print("\n❌ 로드된 계정이 없습니다.")
            print("\n💡 샘플 계정 파일을 생성할까요? (y/n): ", end="")
            response = input().strip().lower()
            if response == 'y':
                account_manager.create_sample_accounts_file()
    else:
        print("❌ 잘못된 선택입니다.")


if __name__ == "__main__":
    try:
        interactive_test()
    except KeyboardInterrupt:
        print("\n\n⚠️  테스트 중단됨")
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()