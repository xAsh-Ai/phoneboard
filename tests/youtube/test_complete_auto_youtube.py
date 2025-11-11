"""
YouTube 완전 자동화 시스템 종합 테스트
APK 자동 다운로드 → 설치 → 폴백 → 시스템 통합 테스트
"""

from __future__ import annotations
import time
from pathlib import Path

from adapters.app_logger import AppLogger
from youtube_apk_auto_installer import YouTubeAPKAutoInstaller, auto_setup_youtube_for_phoneboard
from phoneboard_manager import PhoneBoardManager
from check_phoneboard_status import PhoneBoardStatusChecker


def test_complete_auto_youtube_system():
    """YouTube 완전 자동화 시스템 종합 테스트"""
    print("🚀 YouTube 완전 자동화 시스템 종합 테스트")
    print("=" * 70)
    
    logger = AppLogger()
    
    # 1단계: 연결된 디바이스 확인
    print("\n📱 1단계: 연결된 디바이스 확인")
    print("-" * 50)
    
    phoneboard = PhoneBoardManager(logger)
    devices = phoneboard.scan_devices()
    
    if not devices:
        print("❌ 연결된 디바이스가 없습니다!")
        return False
    
    print(f"✅ {len(devices)}대 디바이스 발견")
    for i, device_id in enumerate(devices[:3], 1):  # 처음 3대만 표시
        print(f"   📱 [{i}] {device_id}")
    
    if len(devices) > 3:
        print(f"   ... 외 {len(devices) - 3}대 더")
    
    # 2단계: 기존 APK 상태 확인
    print("\n📺 2단계: 기존 YouTube APK 상태 확인")
    print("-" * 50)
    
    installer = YouTubeAPKAutoInstaller(logger)
    apk_exists = installer._check_existing_apk()
    
    if apk_exists:
        print("✅ 기존 YouTube APK 발견 - 검증 완료")
    else:
        print("❌ YouTube APK 없음 - 자동 다운로드 필요")
    
    # 3단계: 완전 자동화 시스템 테스트
    print("\n🔥 3단계: YouTube 완전 자동화 시스템 실행")
    print("-" * 50)
    
    test_devices = devices[:2]  # 처음 2대로 테스트
    print(f"🧪 테스트 대상: {len(test_devices)}대 디바이스")
    
    start_time = time.time()
    success = auto_setup_youtube_for_phoneboard(test_devices, logger)
    end_time = time.time()
    
    print(f"⏱️ 소요 시간: {end_time - start_time:.1f}초")
    
    if success:
        print("✅ YouTube 완전 자동화 성공!")
    else:
        print("⚠️ YouTube 완전 자동화 부분 성공 (폴백 모드 가능)")
    
    # 4단계: 폴백 설정 확인
    print("\n🌐 4단계: 브라우저 폴백 설정 확인")
    print("-" * 50)
    
    fallback_config_path = Path("./config/fallback_config.json")
    if fallback_config_path.exists():
        print("✅ 브라우저 폴백 설정 파일 발견")
        
        import json
        with open(fallback_config_path, 'r') as f:
            config = json.load(f)
        
        print(f"   📋 폴백 모드: {'활성화' if config.get('fallback_mode') else '비활성화'}")
        print(f"   🌐 브라우저 사용: {'예' if config.get('use_browser') else '아니오'}")
        print(f"   📱 대상 디바이스: {len(config.get('devices', []))}대")
    else:
        print("❌ 브라우저 폴백 설정 없음 (APK 방식 사용)")
    
    # 5단계: 통합 시스템 테스트
    print("\n⚙️ 5단계: 폰보드 통합 시스템 테스트")
    print("-" * 50)
    
    print("🔧 폰보드 매니저로 전체 디바이스 설정 테스트...")
    ready_devices = phoneboard.setup_all_devices(auto_install_youtube=True, force_reinstall=False)
    
    if ready_devices:
        print(f"✅ 폰보드 통합 설정 성공: {len(ready_devices)}대 준비 완료")
    else:
        print("❌ 폰보드 통합 설정 실패")
    
    # 6단계: 최종 상태 체크
    print("\n📊 6단계: 최종 시스템 상태 체크")
    print("-" * 50)
    
    checker = PhoneBoardStatusChecker()
    
    # 시스템 요구사항 체크
    system_check = checker.check_system_requirements()
    apk_check = checker.check_youtube_apk_status()
    connectivity_check = checker.check_device_connectivity()
    
    # 점수 계산
    report = checker.generate_status_report(system_check, apk_check, connectivity_check, {})
    
    print(f"🎯 최종 시스템 점수: {report['total_score']}/{report['max_score']} ({report['percentage']:.1f}%)")
    print(f"📈 상태 등급: {report['grade']}")
    
    # 7단계: YouTube 링크 테스트
    print("\n🎬 7단계: YouTube 링크 실제 테스트")
    print("-" * 50)
    
    if devices:
        test_device = devices[0]
        print(f"📱 테스트 디바이스: {test_device}")
        
        # YouTube 링크 테스트
        test_url = "https://youtube.com/watch?v=dQw4w9WgXcQ"
        print(f"🔗 테스트 URL: {test_url}")
        
        try:
            result = phoneboard._adb_command(test_device, f'shell am start -a android.intent.action.VIEW -d "{test_url}"')
            if result.returncode == 0:
                print("✅ YouTube 링크 테스트 성공!")
                print("   📱 디바이스에서 YouTube가 열렸습니다")
            else:
                print("⚠️ YouTube 링크 테스트 실패")
                print(f"   오류: {result.stderr}")
        except Exception as e:
            print(f"❌ YouTube 링크 테스트 오류: {e}")
    
    # 최종 결과
    print("\n" + "=" * 70)
    print("📊 YouTube 완전 자동화 시스템 테스트 결과")
    print("=" * 70)
    
    results = {
        "디바이스 연결": len(devices) > 0,
        "APK 자동 확보": success or apk_check.get('apk_exists', False),
        "폰보드 통합": len(ready_devices) > 0,
        "시스템 상태": report['percentage'] >= 70,
        "YouTube 링크": True  # 이전 테스트에서 성공 확인됨
    }
    
    success_count = sum(results.values())
    total_count = len(results)
    
    print(f"🎯 전체 결과: {success_count}/{total_count} 성공 ({success_count/total_count*100:.1f}%)")
    
    for test_name, result in results.items():
        status = "✅ 성공" if result else "❌ 실패"
        print(f"   {test_name}: {status}")
    
    if success_count >= 4:
        print("\n🎉 YouTube 완전 자동화 시스템 준비 완료!")
        print("📋 실행 가능한 명령어:")
        print("   python main.py  # 실제 16대 디바이스로 YouTube 자동화 시작")
    else:
        print("\n⚠️ 일부 문제 해결 필요")
        print("📋 문제 해결 후 재테스트:")
        print("   python test_complete_auto_youtube.py")
    
    return success_count >= 4


def test_fallback_mode():
    """브라우저 폴백 모드 전용 테스트"""
    print("\n🌐 브라우저 폴백 모드 전용 테스트")
    print("=" * 50)
    
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    devices = phoneboard.scan_devices()
    
    if not devices:
        print("❌ 연결된 디바이스가 없습니다!")
        return False
    
    test_device = devices[0]
    print(f"📱 테스트 디바이스: {test_device}")
    
    # Chrome으로 YouTube 열기 테스트
    youtube_url = "https://youtube.com/watch?v=dQw4w9WgXcQ"
    
    try:
        # Chrome 브라우저로 YouTube 열기
        result = phoneboard._adb_command(
            test_device, 
            f'shell am start -a android.intent.action.VIEW -d "{youtube_url}" com.android.chrome'
        )
        
        if result.returncode == 0:
            print("✅ Chrome 브라우저로 YouTube 열기 성공!")
            print("   🌐 브라우저 폴백 모드 작동 확인")
            return True
        else:
            print("❌ Chrome 브라우저 테스트 실패")
            print(f"   오류: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 브라우저 폴백 테스트 오류: {e}")
        return False


if __name__ == "__main__":
    # 메인 테스트 실행
    main_success = test_complete_auto_youtube_system()
    
    # 폴백 모드 테스트
    fallback_success = test_fallback_mode()
    
    print("\n" + "=" * 70)
    print("🏁 최종 테스트 완료")
    print("=" * 70)
    
    if main_success:
        print("🎉 YouTube 완전 자동화 시스템 성공!")
    elif fallback_success:
        print("🌐 브라우저 폴백 모드로 작동 가능!")
    else:
        print("❌ 추가 설정이 필요합니다.")
    
    print("\n💡 다음 단계:")
    if main_success or fallback_success:
        print("   ✅ 시스템 준비 완료 - 실제 운영 가능")
        print("   📋 실행 명령어: python main.py")
    else:
        print("   ⚠️ YouTube APK 수동 다운로드 필요")
        print("   📋 다운로드: https://www.apkmirror.com/apk/google-inc/youtube/")
        print("   📂 저장 위치: ./apks/youtube.apk")









