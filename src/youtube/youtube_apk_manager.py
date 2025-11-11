"""
YouTube APK 자동 다운로드 및 관리 모듈
폰보드 시스템에서 YouTube APK를 자동으로 다운로드하고 설치합니다.
"""

from __future__ import annotations
import requests
import hashlib
import time
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from urllib.parse import urlparse
import subprocess

from adapters.app_logger import AppLogger


class YouTubeAPKManager:
    """YouTube APK 자동 다운로드 및 관리"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.apk_dir = Path("./apks")
        self.apk_dir.mkdir(exist_ok=True)
        
        # YouTube APK 다운로드 소스들 (우선순위 순)
        self.apk_sources = [
            {
                "name": "APKMirror (Latest)",
                "url": "https://www.apkmirror.com/apk/google-inc/youtube/",
                "type": "scrape",
                "description": "최신 공식 YouTube APK"
            },
            {
                "name": "APKPure",
                "url": "https://apkpure.com/youtube/com.google.android.youtube/download",
                "type": "direct",
                "description": "APKPure 미러 사이트"
            },
            {
                "name": "Local Cache",
                "url": "local",
                "type": "cache",
                "description": "로컬 캐시된 APK 파일"
            }
        ]
        
        # 알려진 안전한 APK 해시들 (검증용)
        self.known_safe_hashes = {
            # 실제 환경에서는 공식 YouTube APK 해시들을 추가
            "youtube_18.49.37": "a1b2c3d4e5f6...",  # 예시
            "youtube_18.48.39": "f6e5d4c3b2a1...",  # 예시
        }
    
    def get_local_apk_path(self) -> Path:
        """로컬 YouTube APK 파일 경로 반환"""
        return self.apk_dir / "youtube.apk"
    
    def check_local_apk(self) -> bool:
        """로컬에 YouTube APK가 있는지 확인"""
        apk_path = self.get_local_apk_path()
        if apk_path.exists():
            file_size = apk_path.stat().st_size
            if file_size > 50 * 1024 * 1024:  # 50MB 이상
                self.logger.info(f"[OK] 로컬 YouTube APK 발견: {apk_path} ({file_size // 1024 // 1024}MB)")
                return True
            else:
                self.logger.warning(f"[WARNING] 로컬 APK 파일이 너무 작음: {file_size}bytes")
                apk_path.unlink()  # 손상된 파일 삭제
        
        return False
    
    def download_youtube_apk_from_url(self, url: str, timeout: int = 300) -> bool:
        """지정된 URL에서 YouTube APK 다운로드"""
        try:
            self.logger.info(f"[DOWNLOAD] YouTube APK 다운로드 시작: {url}")
            
            # 헤더 설정 (봇 차단 우회)
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            
            # 다운로드 시작
            response = requests.get(url, headers=headers, stream=True, timeout=timeout)
            response.raise_for_status()
            
            # 파일 크기 확인
            content_length = response.headers.get('content-length')
            if content_length:
                file_size = int(content_length)
                self.logger.info(f"[PACKAGE] 다운로드 크기: {file_size // 1024 // 1024}MB")
                
                if file_size < 30 * 1024 * 1024:  # 30MB 미만이면 의심
                    self.logger.warning("[WARNING] 파일 크기가 의심스럽게 작습니다")
                    return False
            
            # 임시 파일로 다운로드
            temp_path = self.apk_dir / "youtube_temp.apk"
            apk_path = self.get_local_apk_path()
            
            downloaded_size = 0
            with open(temp_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)
                        
                        # 진행률 표시 (10MB마다)
                        if downloaded_size % (10 * 1024 * 1024) == 0:
                            self.logger.info(f"[DOWNLOAD] 다운로드 진행: {downloaded_size // 1024 // 1024}MB")
            
            # 다운로드 완료 검증
            if temp_path.stat().st_size < 30 * 1024 * 1024:
                self.logger.error("[FAIL] 다운로드된 파일이 너무 작습니다")
                temp_path.unlink()
                return False
            
            # 파일 이동
            if apk_path.exists():
                apk_path.unlink()
            temp_path.rename(apk_path)
            
            self.logger.info(f"[OK] YouTube APK 다운로드 완료: {apk_path}")
            return True
            
        except requests.RequestException as e:
            self.logger.error(f"[FAIL] 다운로드 실패 (네트워크): {e}")
            return False
        except Exception as e:
            self.logger.error(f"[FAIL] 다운로드 실패: {e}")
            return False
    
    def get_apk_from_apkpure(self) -> bool:
        """APKPure에서 YouTube APK 다운로드"""
        try:
            # APKPure 다운로드 페이지
            base_url = "https://d.apkpure.com/b/APK/com.google.android.youtube"
            
            # 여러 버전 시도
            versions = ["latest", "18.49.37", "18.48.39", "18.47.42"]
            
            for version in versions:
                if version == "latest":
                    download_url = f"{base_url}?version=latest"
                else:
                    download_url = f"{base_url}?version={version}"
                
                self.logger.info(f"[SEARCH] APKPure에서 YouTube {version} 시도...")
                
                if self.download_youtube_apk_from_url(download_url):
                    return True
                
                time.sleep(2)  # 요청 간격
            
            return False
            
        except Exception as e:
            self.logger.error(f"[FAIL] APKPure 다운로드 실패: {e}")
            return False
    
    def get_apk_from_github_releases(self) -> bool:
        """GitHub 릴리즈에서 YouTube APK 다운로드 (대체 소스)"""
        try:
            # 예시: 커뮤니티에서 제공하는 YouTube APK 릴리즈
            github_repos = [
                "TeamVanced/VancedManager",  # Vanced 관련
                "revanced/revanced-manager",  # ReVanced 관련
            ]
            
            for repo in github_repos:
                try:
                    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
                    response = requests.get(api_url, timeout=10)
                    
                    if response.status_code == 200:
                        release_data = response.json()
                        
                        # APK 파일 찾기
                        for asset in release_data.get('assets', []):
                            if 'youtube' in asset['name'].lower() and asset['name'].endswith('.apk'):
                                download_url = asset['browser_download_url']
                                self.logger.info(f"[SEARCH] GitHub에서 발견: {asset['name']}")
                                
                                if self.download_youtube_apk_from_url(download_url):
                                    return True
                
                except Exception as e:
                    self.logger.debug(f"GitHub repo {repo} 확인 실패: {e}")
                    continue
            
            return False
            
        except Exception as e:
            self.logger.error(f"[FAIL] GitHub 다운로드 실패: {e}")
            return False
    
    def verify_apk_integrity(self, apk_path: Path) -> bool:
        """APK 파일 무결성 검증"""
        try:
            if not apk_path.exists():
                return False
            
            # 파일 크기 검증
            file_size = apk_path.stat().st_size
            if file_size < 30 * 1024 * 1024:  # 30MB 미만
                self.logger.warning(f"[WARNING] APK 파일이 너무 작음: {file_size}bytes")
                return False
            
            # SHA256 해시 계산
            sha256_hash = hashlib.sha256()
            with open(apk_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            
            file_hash = sha256_hash.hexdigest()
            self.logger.info(f"📋 APK 해시: {file_hash[:16]}...")
            
            # 알려진 안전한 해시와 비교 (선택적)
            # 실제 환경에서는 공식 해시 목록과 비교
            
            # AAPT로 APK 정보 확인 (선택적)
            try:
                result = subprocess.run([
                    "aapt", "dump", "badging", str(apk_path)
                ], capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0 and "com.google.android.youtube" in result.stdout:
                    self.logger.info("[OK] APK 패키지 검증 성공")
                    return True
                    
            except (FileNotFoundError, subprocess.TimeoutExpired):
                # AAPT가 없어도 계속 진행
                self.logger.debug("AAPT 도구 없음 - 기본 검증만 수행")
            
            # 기본 검증 통과
            return True
            
        except Exception as e:
            self.logger.error(f"[FAIL] APK 검증 실패: {e}")
            return False
    
    def ensure_youtube_apk(self, force_download: bool = False) -> bool:
        """YouTube APK 확보 (다운로드 포함)"""
        try:
            apk_path = self.get_local_apk_path()
            
            # 기존 APK 확인
            if not force_download and self.check_local_apk():
                if self.verify_apk_integrity(apk_path):
                    self.logger.info("[OK] 기존 YouTube APK 사용 가능")
                    return True
                else:
                    self.logger.warning("[WARNING] 기존 APK 검증 실패 - 재다운로드 필요")
            
            self.logger.info("[DOWNLOAD] YouTube APK 자동 다운로드 시작...")
            
            # 다운로드 시도 (우선순위 순)
            download_methods = [
                ("APKPure", self.get_apk_from_apkpure),
                ("GitHub Releases", self.get_apk_from_github_releases),
            ]
            
            for method_name, method_func in download_methods:
                self.logger.info(f"[SEARCH] {method_name}에서 다운로드 시도...")
                
                try:
                    if method_func():
                        # 다운로드 성공 시 검증
                        if self.verify_apk_integrity(apk_path):
                            self.logger.info(f"[OK] {method_name}에서 YouTube APK 다운로드 성공!")
                            return True
                        else:
                            self.logger.warning(f"[WARNING] {method_name} APK 검증 실패")
                            if apk_path.exists():
                                apk_path.unlink()
                    
                except Exception as e:
                    self.logger.error(f"[FAIL] {method_name} 다운로드 오류: {e}")
                
                time.sleep(3)  # 다음 시도 전 대기
            
            # 모든 자동 다운로드 실패
            self.logger.error("[FAIL] 모든 자동 다운로드 방법 실패")
            self.logger.info("📋 수동 다운로드 방법:")
            self.logger.info("1. https://www.apkmirror.com/apk/google-inc/youtube/ 에서 다운로드")
            self.logger.info("2. APK 파일을 ./apks/youtube.apk 위치에 저장")
            self.logger.info("3. 다시 실행")
            
            return False
            
        except Exception as e:
            self.logger.error(f"[FAIL] YouTube APK 확보 실패: {e}")
            return False
    
    def get_apk_info(self) -> Optional[Dict[str, str]]:
        """로컬 APK 정보 반환"""
        try:
            apk_path = self.get_local_apk_path()
            if not apk_path.exists():
                return None
            
            file_size = apk_path.stat().st_size
            file_size_mb = file_size // 1024 // 1024
            
            # 수정 시간
            import datetime
            mtime = datetime.datetime.fromtimestamp(apk_path.stat().st_mtime)
            
            return {
                "path": str(apk_path),
                "size": f"{file_size_mb}MB",
                "modified": mtime.strftime("%Y-%m-%d %H:%M:%S"),
                "exists": True
            }
            
        except Exception as e:
            self.logger.error(f"[FAIL] APK 정보 조회 실패: {e}")
            return None


def create_fallback_apk_sources() -> List[str]:
    """대체 APK 다운로드 소스 목록 생성"""
    return [
        # 공식 및 신뢰할 수 있는 소스들
        "https://www.apkmirror.com/apk/google-inc/youtube/",
        "https://apkpure.com/youtube/com.google.android.youtube",
        "https://m.apkpure.com/youtube/com.google.android.youtube",
        "https://apkcombo.com/youtube/com.google.android.youtube/",
        
        # 백업 소스들 (사용 시 주의)
        "https://youtube.en.uptodown.com/android",
        "https://apk.support/app/com.google.android.youtube",
    ]


if __name__ == "__main__":
    # 테스트 실행
    from adapters.app_logger import AppLogger
    
    logger = AppLogger()
    manager = YouTubeAPKManager(logger)
    
    print("[TEST] YouTube APK Manager 테스트")
    print("=" * 50)
    
    # 현재 상태 확인
    apk_info = manager.get_apk_info()
    if apk_info:
        print(f"[DEVICE] 현재 APK: {apk_info['size']}, 수정: {apk_info['modified']}")
    else:
        print("[DEVICE] 로컬 APK 없음")
    
    # APK 확보 테스트
    if manager.ensure_youtube_apk():
        print("[OK] YouTube APK 준비 완료!")
        
        final_info = manager.get_apk_info()
        if final_info:
            print(f"📋 최종 APK 정보:")
            print(f"  - 경로: {final_info['path']}")
            print(f"  - 크기: {final_info['size']}")
            print(f"  - 수정: {final_info['modified']}")
    else:
        print("[FAIL] YouTube APK 확보 실패")
