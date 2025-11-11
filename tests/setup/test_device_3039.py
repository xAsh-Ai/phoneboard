"""
Device 3039 자동 로그인 테스트 (비대화형 모드)
hathithanhnhan475@gmail.com 계정으로 직접 실행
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
from src.youtube.account_manager import GoogleAccount
from src.adapters.app_logger import AppLogger
import time


def main():
    """Device 3039에서 자동 로그인 테스트"""
    logger = AppLogger()

    print("=" * 60)
    print("🧪 Device 3039 자동 로그인 테스트")
    print("=" * 60)

    # 테스트 계정 및 디바이스 설정
    test_account = GoogleAccount(
        email="hathithanhnhan475@gmail.com",
        password="hv34QSj1miXt11F"
    )
    device_id = "988b19394652323039"

    print(f"\n📱 테스트 디바이스: {device_id}")
    print(f"👤 테스트 계정: {test_account.email}")
    print()

    # 자동화 객체 생성
    automation = BrowserYouTubeAutomation(device_id, logger)

    # 1단계: Chrome 데이터 초기화
    print("🧹 1단계: Chrome 데이터 초기화...")
    automation.clear_chrome_data()
    time.sleep(2)

    # 2단계: Google 로그인
    print("\n🔐 2단계: Google 로그인 시작...")
    if automation.google_login(test_account):
        print("✅ 로그인 성공!")
        print("\n🎉 테스트 완료 - Google detection 우회 성공!")
        return True
    else:
        print("❌ 로그인 실패")
        print("\n⚠️  Google detection 발생 가능성 높음")
        return False


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  테스트 중단됨")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
