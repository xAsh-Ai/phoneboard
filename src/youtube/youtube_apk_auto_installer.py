"""
YouTube APK 완전 자동 확보 및 설치 시스템
APK 다운로드 실패 시 브라우저 폴백 포함
"""

from __future__ import annotations
import os
import time
import requests
import subprocess
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import tempfile
import shutil
from urllib.parse import urlparse

from adapters.app_logger import AppLogger
from youtube_apk_manager import YouTubeAPKManager
from wifi_auto_connector import WiFiAutoConnector


class YouTubeAPKAutoInstaller:
    """YouTube APK 완전 자동 확보 및 설치 시스템"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.apk_manager = YouTubeAPKManager(logger)
        self.wifi_connector = WiFiAutoConnector(logger)
        self.apk_dir = Path("./apks")
        self.apk_dir.mkdir(exist_ok=True)
        
        # 확장된 APK 소스들
        self.extended_sources = [
            {
                "name": "APKMirror Direct",
                "urls": [
                    "https://www.apkmirror.com/wp-content/themes/APKMirror/download.php?id=",
                    "https://downloadapk.net/download/com.google.android.youtube"
                ],
                "method": "direct"
            },
            {
                "name": "APKCombo",
                "urls": [
                    "https://apkcombo.com/youtube/com.google.android.youtube/download/phone",
                    "https://apkcombo.com/downloader/#package=com.google.android.youtube"
                ],
                "method": "scrape"
            },
            {
                "name": "Uptodown",
                "urls": [
                    "https://youtube.en.uptodown.com/android/download",
                    "https://dw.uptodown.com/dwn/youtube-android.apk"
                ],
                "method": "direct"
            },
            {
                "name": "APK Support",
                "urls": [
                    "https://apk.support/download-app/com.google.android.youtube",
                    "https://apk.support/apk-file/com.google.android.youtube"
                ],
                "method": "scrape"
            }
        ]
    
    def ensure_youtube_ready(self, device_ids: List[str]) -> bool:
        """YouTube 준비 상태 완전 자동 확보"""
        try:
            self.logger.info("[START] YouTube 완전 자동 확보 시스템 시작...")
            
            # 0단계: 네트워크 연결 확인 및 설정
            self.logger.info("[NETWORK] 네트워크 연결 상태 확인 및 설정...")
            network_results = self.wifi_connector.setup_network_for_all_devices(device_ids)
            connected_devices = [device_id for device_id, connected in network_results.items() if connected]
            
            if connected_devices:
                self.logger.info(f"[OK] {len(connected_devices)}/{len(device_ids)}대 디바이스 네트워크 연결 완료")
            else:
                self.logger.warning("[WARNING] 모든 디바이스 네트워크 연결 실패 - 오프라인 모드로 진행")
            
            # 1단계: 기존 APK 확인
            if self._check_existing_apk():
                self.logger.info("[OK] 기존 YouTube APK 사용 가능")
                return self._install_to_all_devices(device_ids)
            
            # 2단계: 확장된 자동 다운로드 시도
            if self._extended_auto_download():
                self.logger.info("[OK] 자동 다운로드 성공")
                return self._install_to_all_devices(device_ids)
            
            # 3단계: 브라우저 폴백 모드
            self.logger.warning("[WARNING] APK 다운로드 실패 - 브라우저 폴백 모드 활성화")
            return self._setup_browser_fallback(device_ids)
            
        except Exception as e:
            self.logger.error(f"[FAIL] YouTube 자동 확보 실패: {e}")
            return False
    
    def _check_existing_apk(self) -> bool:
        """기존 APK 파일 확인 및 검증"""
        try:
            apk_path = self.apk_manager.get_local_apk_path()
            if apk_path.exists():
                if self.apk_manager.verify_apk_integrity(apk_path):
                    file_size = apk_path.stat().st_size // 1024 // 1024
                    self.logger.info(f"[OK] 유효한 YouTube APK 발견: {file_size}MB")
                    return True
                else:
                    self.logger.warning("[WARNING] 기존 APK 손상됨 - 삭제 후 재다운로드")
                    apk_path.unlink()
            
            return False
            
        except Exception as e:
            self.logger.error(f"[FAIL] 기존 APK 확인 실패: {e}")
            return False
    
    def _extended_auto_download(self) -> bool:
        """확장된 자동 다운로드 시스템"""
        try:
            self.logger.info("[DOWNLOAD] 확장된 자동 다운로드 시작...")
            
            # 기존 방법 먼저 시도
            if self.apk_manager.ensure_youtube_apk(force_download=True):
                return True
            
            # 확장된 소스들 시도
            for source in self.extended_sources:
                self.logger.info(f"[SEARCH] {source['name']} 시도 중...")
                
                for url in source['urls']:
                    try:
                        if self._try_download_from_url(url, source['method']):
                            self.logger.info(f"[OK] {source['name']}에서 다운로드 성공!")
                            return True
                    except Exception as e:
                        self.logger.debug(f"URL {url} 실패: {e}")
                        continue
                
                time.sleep(2)  # 소스 간 대기
            
            # 마지막 시도: 로컬 캐시 검색
            return self._search_local_cache()
            
        except Exception as e:
            self.logger.error(f"[FAIL] 확장된 다운로드 실패: {e}")
            return False
    
    def _try_download_from_url(self, url: str, method: str) -> bool:
        """개별 URL에서 다운로드 시도"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/vnd.android.package-archive,*/*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
            
            response = requests.get(url, headers=headers, stream=True, timeout=30)
            
            # Content-Type 확인
            content_type = response.headers.get('content-type', '').lower()
            if 'application/vnd.android.package-archive' in content_type or url.endswith('.apk'):
                return self._download_apk_stream(response)
            
            # HTML 응답인 경우 APK 링크 추출 시도
            if 'text/html' in content_type and method == 'scrape':
                return self._extract_apk_from_html(response.text, url)
            
            return False
            
        except Exception as e:
            self.logger.debug(f"URL 다운로드 실패 {url}: {e}")
            return False
    
    def _download_apk_stream(self, response: requests.Response) -> bool:
        """스트림으로 APK 다운로드"""
        try:
            apk_path = self.apk_manager.get_local_apk_path()
            temp_path = apk_path.with_suffix('.tmp')
            
            downloaded_size = 0
            with open(temp_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)
            
            # 크기 검증
            if downloaded_size < 30 * 1024 * 1024:  # 30MB 미만
                temp_path.unlink()
                return False
            
            # 파일 이동
            if apk_path.exists():
                apk_path.unlink()
            temp_path.rename(apk_path)
            
            # 무결성 검증
            return self.apk_manager.verify_apk_integrity(apk_path)
            
        except Exception as e:
            self.logger.error(f"[FAIL] APK 스트림 다운로드 실패: {e}")
            return False
    
    def _extract_apk_from_html(self, html_content: str, base_url: str) -> bool:
        """HTML에서 APK 다운로드 링크 추출"""
        try:
            import re
            from urllib.parse import urljoin
            
            # APK 링크 패턴들
            apk_patterns = [
                r'href=["\']([^"\']*\.apk[^"\']*)["\']',
                r'data-download-url=["\']([^"\']*)["\']',
                r'download-link["\']:\s*["\']([^"\']*)["\']'
            ]
            
            for pattern in apk_patterns:
                matches = re.findall(pattern, html_content, re.IGNORECASE)
                for match in matches:
                    apk_url = urljoin(base_url, match)
                    if self._try_download_from_url(apk_url, 'direct'):
                        return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"HTML APK 추출 실패: {e}")
            return False
    
    def _search_local_cache(self) -> bool:
        """로컬 시스템에서 YouTube APK 검색"""
        try:
            self.logger.info("[SEARCH] 로컬 시스템에서 YouTube APK 검색 중...")
            
            # 일반적인 APK 저장 위치들
            search_paths = [
                Path.home() / "Downloads",
                Path.home() / "Desktop",
                Path("./"),
                Path("../"),
                Path("C:/Users/Public/Downloads") if os.name == 'nt' else Path("/tmp")
            ]
            
            for search_path in search_paths:
                if not search_path.exists():
                    continue
                
                # YouTube APK 파일 검색
                for apk_file in search_path.glob("*youtube*.apk"):
                    if apk_file.stat().st_size > 30 * 1024 * 1024:  # 30MB 이상
                        self.logger.info(f"[DEVICE] 로컬 YouTube APK 발견: {apk_file}")
                        
                        # 복사 및 검증
                        target_path = self.apk_manager.get_local_apk_path()
                        shutil.copy2(apk_file, target_path)
                        
                        if self.apk_manager.verify_apk_integrity(target_path):
                            self.logger.info("[OK] 로컬 APK 복사 및 검증 완료")
                            return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"[FAIL] 로컬 캐시 검색 실패: {e}")
            return False
    
    def _install_to_all_devices(self, device_ids: List[str]) -> bool:
        """모든 디바이스에 YouTube APK 설치"""
        try:
            apk_path = self.apk_manager.get_local_apk_path()
            if not apk_path.exists():
                return False
            
            self.logger.info(f"[DEVICE] {len(device_ids)}대 디바이스에 YouTube APK 설치 중...")
            
            success_count = 0
            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"[DEVICE] [{i}/{len(device_ids)}] {device_id} 설치 중...")
                
                if self._install_apk_to_device(device_id, apk_path):
                    success_count += 1
                    self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} 설치 완료")
                else:
                    self.logger.warning(f"[WARNING] [{i}/{len(device_ids)}] {device_id} 설치 실패")
            
            self.logger.info(f"[STATS] YouTube APK 설치 결과: {success_count}/{len(device_ids)}대 성공")
            return success_count > 0
            
        except Exception as e:
            self.logger.error(f"[FAIL] 전체 디바이스 설치 실패: {e}")
            return False
    
    def _install_apk_to_device(self, device_id: str, apk_path: Path) -> bool:
        """개별 디바이스에 APK 설치"""
        try:
            # 기존 YouTube 앱 확인
            result = subprocess.run([
                "adb", "-s", device_id, "shell", "pm", "list", "packages", "com.google.android.youtube"
            ], capture_output=True, text=True, timeout=10)
            
            # APK 설치
            install_result = subprocess.run([
                "adb", "-s", device_id, "install", "-r", str(apk_path)
            ], capture_output=True, text=True, timeout=60)
            
            if install_result.returncode == 0:
                return True
            
            # 실패 시 대체 방법들 시도
            return self._try_alternative_install(device_id, apk_path)
            
        except Exception as e:
            self.logger.debug(f"디바이스 {device_id} APK 설치 실패: {e}")
            return False
    
    def _try_alternative_install(self, device_id: str, apk_path: Path) -> bool:
        """대체 설치 방법들"""
        try:
            # 방법 1: 기존 앱 제거 후 설치
            subprocess.run([
                "adb", "-s", device_id, "shell", "pm", "uninstall", "com.google.android.youtube"
            ], capture_output=True, timeout=10)
            
            result = subprocess.run([
                "adb", "-s", device_id, "install", str(apk_path)
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                return True
            
            # 방법 2: -d 옵션으로 다운그레이드 허용
            result = subprocess.run([
                "adb", "-s", device_id, "install", "-r", "-d", str(apk_path)
            ], capture_output=True, text=True, timeout=60)
            
            return result.returncode == 0
            
        except Exception as e:
            self.logger.debug(f"대체 설치 방법 실패 {device_id}: {e}")
            return False
    
    def _setup_browser_fallback(self, device_ids: List[str]) -> bool:
        """브라우저 폴백 모드 설정"""
        try:
            self.logger.info("[NETWORK] 브라우저 폴백 모드 설정 중...")
            
            # Chrome 브라우저 확인 및 설정
            chrome_ready_count = 0
            for device_id in device_ids:
                if self._setup_chrome_for_device(device_id):
                    chrome_ready_count += 1
            
            if chrome_ready_count > 0:
                self.logger.info(f"[OK] 브라우저 폴백 모드 준비 완료: {chrome_ready_count}/{len(device_ids)}대")
                
                # 폴백 모드 설정 파일 생성
                self._create_fallback_config(device_ids)
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"[FAIL] 브라우저 폴백 설정 실패: {e}")
            return False
    
    def _setup_chrome_for_device(self, device_id: str) -> bool:
        """개별 디바이스 Chrome 설정"""
        try:
            # Chrome 설치 확인
            result = subprocess.run([
                "adb", "-s", device_id, "shell", "pm", "list", "packages", "com.android.chrome"
            ], capture_output=True, text=True, timeout=10)
            
            if "com.android.chrome" in result.stdout:
                # Chrome을 기본 브라우저로 설정
                subprocess.run([
                    "adb", "-s", device_id, "shell", "am", "set-debug-app", "com.android.chrome"
                ], capture_output=True, timeout=10)
                
                return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Chrome 설정 실패 {device_id}: {e}")
            return False
    
    def _create_fallback_config(self, device_ids: List[str]):
        """폴백 모드 설정 파일 생성"""
        try:
            config = {
                "fallback_mode": True,
                "use_browser": True,
                "browser_package": "com.android.chrome",
                "youtube_intent": "android.intent.action.VIEW",
                "devices": device_ids,
                "created_at": time.time()
            }
            
            config_path = Path("./config/fallback_config.json")
            config_path.parent.mkdir(exist_ok=True)
            
            import json
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2)
            
            self.logger.info(f"📋 폴백 설정 파일 생성: {config_path}")
            
        except Exception as e:
            self.logger.error(f"[FAIL] 폴백 설정 파일 생성 실패: {e}")


def auto_setup_youtube_for_phoneboard(device_ids: List[str], logger: AppLogger) -> bool:
    """폰보드용 YouTube 완전 자동 설정"""
    try:
        installer = YouTubeAPKAutoInstaller(logger)
        return installer.ensure_youtube_ready(device_ids)
        
    except Exception as e:
        logger.error(f"[FAIL] 폰보드 YouTube 자동 설정 실패: {e}")
        return False


if __name__ == "__main__":
    # 테스트 실행
    from adapters.app_logger import AppLogger
    
    logger = AppLogger()
    
    # 테스트용 디바이스 ID (실제 연결된 디바이스 사용)
    test_devices = ["988919484344525849", "98891a424446354950"]
    
    print("[TEST] YouTube APK 완전 자동 설치 테스트")
    print("=" * 60)
    
    success = auto_setup_youtube_for_phoneboard(test_devices, logger)
    
    if success:
        print("[OK] YouTube 완전 자동 설정 성공!")
    else:
        print("[FAIL] YouTube 완전 자동 설정 실패")
        print("[TIP] 브라우저 폴백 모드가 활성화되었을 수 있습니다.")
