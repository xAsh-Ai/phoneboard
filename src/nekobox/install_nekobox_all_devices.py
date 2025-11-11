"""
16대 PhoneBoard 디바이스에 NekoBox 일괄 설치
고정 IP는 사용자가 직접 지정 예정
"""

import subprocess
import time
from pathlib import Path
from typing import List, Dict, Tuple

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager


class NekoBoxBulkInstaller:
    """NekoBox 일괄 설치 도구"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.apk_path = Path("./apks/NekoBox-1.4.0-arm64-v8a.apk")
        
    def install_nekobox_to_all_devices(self, device_ids: List[str]) -> Dict[str, bool]:
        """모든 디바이스에 NekoBox 설치"""
        
        self.logger.info(f"🚀 {len(device_ids)}대 디바이스에 NekoBox 일괄 설치 시작")
        self.logger.info("=" * 60)
        
        # APK 파일 존재 확인
        if not self.apk_path.exists():
            self.logger.error(f"❌ NekoBox APK 파일을 찾을 수 없습니다: {self.apk_path}")
            self.logger.info("💡 먼저 다음 명령어로 APK를 다운로드하세요:")
            self.logger.info("   python nekobox_downloader.py")
            return {}
        
        self.logger.info(f"✅ NekoBox APK 발견: {self.apk_path}")
        self.logger.info(f"📊 APK 크기: {self.apk_path.stat().st_size // 1024 // 1024}MB")
        
        results = {}
        
        # 각 디바이스별 설치 진행
        for i, device_id in enumerate(device_ids, 1):
            self.logger.info(f"\n📱 [{i}/{len(device_ids)}] {device_id} NekoBox 설치 중...")
            
            try:
                # 기존 NekoBox 설치 확인
                if self._check_nekobox_installed(device_id):
                    self.logger.info(f"✅ [{i}/{len(device_ids)}] {device_id} - NekoBox 이미 설치됨")
                    results[device_id] = True
                    continue
                
                # NekoBox 설치 실행
                if self._install_nekobox_to_device(device_id):
                    self.logger.info(f"✅ [{i}/{len(device_ids)}] {device_id} - NekoBox 설치 성공")
                    results[device_id] = True
                else:
                    self.logger.error(f"❌ [{i}/{len(device_ids)}] {device_id} - NekoBox 설치 실패")
                    results[device_id] = False
                
            except Exception as e:
                self.logger.error(f"❌ [{i}/{len(device_ids)}] {device_id} - 설치 오류: {e}")
                results[device_id] = False
            
            # 디바이스 간 설치 간격
            time.sleep(1)
        
        # 설치 결과 요약
        success_count = sum(results.values())
        self.logger.info(f"\n🎯 NekoBox 설치 완료!")
        self.logger.info("=" * 60)
        self.logger.info(f"📊 설치 결과: {success_count}/{len(device_ids)}대 성공")
        
        # 성공/실패 디바이스 목록
        successful_devices = [device_id for device_id, success in results.items() if success]
        failed_devices = [device_id for device_id, success in results.items() if not success]
        
        if successful_devices:
            self.logger.info(f"✅ 성공한 디바이스 ({len(successful_devices)}대):")
            for device_id in successful_devices:
                self.logger.info(f"   📱 {device_id}")
        
        if failed_devices:
            self.logger.info(f"❌ 실패한 디바이스 ({len(failed_devices)}대):")
            for device_id in failed_devices:
                self.logger.info(f"   📱 {device_id}")
        
        return results
    
    def _check_nekobox_installed(self, device_id: str) -> bool:
        """디바이스에 NekoBox가 설치되어 있는지 확인"""
        try:
            result = subprocess.run([
                'adb', '-s', device_id, 'shell', 'pm', 'list', 'packages', 'moe.nb4a'
            ], capture_output=True, text=True, timeout=10)
            
            return result.returncode == 0 and 'moe.nb4a' in result.stdout
            
        except Exception as e:
            self.logger.debug(f"NekoBox 설치 확인 오류 {device_id}: {e}")
            return False
    
    def _install_nekobox_to_device(self, device_id: str) -> bool:
        """개별 디바이스에 NekoBox 설치"""
        try:
            # APK 설치 실행
            result = subprocess.run([
                'adb', '-s', device_id, 'install', '-r', str(self.apk_path)
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                # 설치 성공 확인
                time.sleep(2)
                return self._check_nekobox_installed(device_id)
            else:
                self.logger.debug(f"APK 설치 실패 {device_id}: {result.stderr}")
                return False
                
        except Exception as e:
            self.logger.debug(f"NekoBox 설치 오류 {device_id}: {e}")
            return False
    
    def verify_all_installations(self, device_ids: List[str]) -> Dict[str, Dict]:
        """모든 디바이스의 NekoBox 설치 상태 확인"""
        
        self.logger.info(f"\n🔍 {len(device_ids)}대 디바이스 NekoBox 설치 상태 검증")
        self.logger.info("-" * 60)
        
        verification_results = {}
        
        for i, device_id in enumerate(device_ids, 1):
            try:
                device_info = {
                    'nekobox_installed': self._check_nekobox_installed(device_id),
                    'app_version': self._get_nekobox_version(device_id),
                    'permissions': self._check_nekobox_permissions(device_id)
                }
                
                verification_results[device_id] = device_info
                
                status = "✅ 정상" if device_info['nekobox_installed'] else "❌ 미설치"
                version = device_info['app_version'] if device_info['app_version'] else "Unknown"
                
                self.logger.info(f"📱 [{i}/{len(device_ids)}] {device_id}: {status} (v{version})")
                
            except Exception as e:
                self.logger.debug(f"검증 오류 {device_id}: {e}")
                verification_results[device_id] = {
                    'nekobox_installed': False,
                    'app_version': None,
                    'permissions': False,
                    'error': str(e)
                }
        
        return verification_results
    
    def _get_nekobox_version(self, device_id: str) -> str:
        """NekoBox 앱 버전 확인"""
        try:
            result = subprocess.run([
                'adb', '-s', device_id, 'shell', 'dumpsys', 'package', 'moe.nb4a'
            ], capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                # 버전 정보 추출
                for line in result.stdout.split('\n'):
                    if 'versionName=' in line:
                        return line.split('versionName=')[1].strip()
            
            return "1.4.0"  # 기본값
            
        except:
            return None
    
    def _check_nekobox_permissions(self, device_id: str) -> bool:
        """NekoBox 앱 권한 확인"""
        try:
            result = subprocess.run([
                'adb', '-s', device_id, 'shell', 'dumpsys', 'package', 'moe.nb4a'
            ], capture_output=True, text=True, timeout=10)
            
            # 네트워크 권한 확인
            return result.returncode == 0 and 'INTERNET' in result.stdout
            
        except:
            return False
    
    def create_installation_report(self, device_ids: List[str], results: Dict[str, bool]) -> str:
        """설치 결과 리포트 생성"""
        
        success_count = sum(results.values())
        total_count = len(device_ids)
        success_rate = (success_count / total_count * 100) if total_count > 0 else 0
        
        report = f"""
🎯 NekoBox 설치 완료 리포트
{'='*60}

📊 설치 통계:
   📱 전체 디바이스: {total_count}대
   ✅ 설치 성공: {success_count}대
   ❌ 설치 실패: {total_count - success_count}대
   📈 성공률: {success_rate:.1f}%

📱 디바이스별 설치 상태:
"""
        
        for device_id, success in results.items():
            status = "✅ 성공" if success else "❌ 실패"
            report += f"   {device_id}: {status}\n"
        
        report += f"""
💡 다음 단계:
   1. 고정 IP 설정 (사용자가 직접 지정)
   2. NekoBox 프록시 설정
   3. 네트워크 연결 테스트
   4. YouTube 자동화 최종 테스트

🚀 준비 완료 시 실행:
   python test_complete_auto_youtube.py
"""
        
        return report


def main():
    """메인 실행 함수"""
    
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    installer = NekoBoxBulkInstaller(logger)
    
    print("🚀 PhoneBoard NekoBox 일괄 설치 시스템")
    print("=" * 60)
    
    # 연결된 디바이스 스캔
    device_ids = phoneboard.scan_devices()
    
    if not device_ids:
        print("❌ 연결된 디바이스가 없습니다!")
        print("💡 해결 방법:")
        print("   1. USB 케이블로 Android 디바이스 연결")
        print("   2. 개발자 옵션 > USB 디버깅 활성화")
        print("   3. 'adb devices' 명령어로 연결 확인")
        return
    
    print(f"📱 {len(device_ids)}대 디바이스 발견")
    print("📋 디바이스 목록:")
    for i, device_id in enumerate(device_ids, 1):
        print(f"   [{i}] {device_id}")
    
    # NekoBox 일괄 설치 실행
    results = installer.install_nekobox_to_all_devices(device_ids)
    
    # 설치 검증
    verification_results = installer.verify_all_installations(device_ids)
    
    # 리포트 생성 및 출력
    report = installer.create_installation_report(device_ids, results)
    print(report)
    
    # 성공률에 따른 안내
    success_count = sum(results.values())
    if success_count == len(device_ids):
        print("🎉 모든 디바이스에 NekoBox 설치 완료!")
        print("📋 다음 단계: 고정 IP 설정을 직접 지정해주세요")
    elif success_count > 0:
        print("⚠️ 일부 디바이스 설치 완료")
        print("💡 실패한 디바이스는 수동으로 재시도 가능")
    else:
        print("❌ 설치 실패")
        print("🔧 문제 해결이 필요합니다")


if __name__ == "__main__":
    main()
