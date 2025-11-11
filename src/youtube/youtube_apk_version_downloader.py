#!/usr/bin/env python3
"""
YouTube APK Version-specific Downloader
Android 버전에 맞는 YouTube APK를 다운로드합니다.

Android 버전별 호환성:
- Android 5-7 (SDK 21-24): YouTube 15.x - 16.x
- Android 8-9 (SDK 26-28): YouTube 17.x - 18.x
- Android 10-11 (SDK 29-30): YouTube 18.x - 19.x
- Android 12+ (SDK 31+): YouTube 19.x+
"""

import requests
from bs4 import BeautifulSoup
import re
from pathlib import Path
from typing import Optional, Dict, List
import time
from adapters.app_logger import AppLogger


class YouTubeAPKVersionDownloader:
    """Android 버전에 맞는 YouTube APK 다운로더"""

    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.apk_dir = Path("./apks")
        self.apk_dir.mkdir(exist_ok=True)
        self.session = requests.Session()

        # Enhanced headers
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
        })

        # SDK 버전별 권장 YouTube 버전
        self.sdk_to_youtube_version = {
            21: "15.43.32",  # Android 5.0
            22: "15.43.32",  # Android 5.1
            23: "16.50.37",  # Android 6.0
            24: "16.50.37",  # Android 7.0
            25: "17.49.37",  # Android 7.1
            26: "17.49.37",  # Android 8.0
            27: "18.05.40",  # Android 8.1
            28: "18.05.40",  # Android 9.0 ← 우리 디바이스
            29: "18.45.43",  # Android 10
            30: "18.45.43",  # Android 11
            31: "19.01.33",  # Android 12
            32: "19.09.37",  # Android 12L
            33: "19.16.39",  # Android 13
            34: "19.43.41",  # Android 14
        }

    def get_compatible_youtube_version(self, sdk_version: int) -> str:
        """SDK 버전에 맞는 YouTube 버전 반환"""
        # 정확히 일치하는 버전이 있으면 반환
        if sdk_version in self.sdk_to_youtube_version:
            return self.sdk_to_youtube_version[sdk_version]

        # 없으면 가장 가까운 낮은 SDK 버전 찾기
        compatible_sdk = max([sdk for sdk in self.sdk_to_youtube_version.keys() if sdk <= sdk_version], default=21)
        return self.sdk_to_youtube_version[compatible_sdk]

    def download_from_apkmirror(self, version: str) -> Optional[Path]:
        """APKMirror에서 특정 버전 다운로드"""
        try:
            self.logger.info(f"📥 APKMirror에서 YouTube v{version} 검색 중...")

            # APKMirror 검색 URL
            search_url = f"https://www.apkmirror.com/apk/google-inc/youtube/youtube-{version.replace('.', '-')}-release/"

            self.logger.info(f"검색 URL: {search_url}")

            response = self.session.get(search_url, timeout=30)
            if response.status_code != 200:
                self.logger.warning(f"APKMirror 검색 실패: {response.status_code}")
                return None

            soup = BeautifulSoup(response.content, 'html.parser')

            # arm64-v8a variant 찾기
            variants = soup.find_all('div', class_='table-row')
            download_link = None

            for variant in variants:
                variant_text = variant.get_text()
                if 'arm64-v8a' in variant_text or 'universal' in variant_text.lower():
                    # Download 버튼 찾기
                    link_elem = variant.find('a', class_='downloadButton')
                    if link_elem and 'href' in link_elem.attrs:
                        download_page = "https://www.apkmirror.com" + link_elem['href']
                        self.logger.info(f"다운로드 페이지 발견: {download_page}")

                        # 다운로드 페이지에서 실제 다운로드 링크 찾기
                        download_link = self._get_apkmirror_download_link(download_page)
                        if download_link:
                            break

            if not download_link:
                self.logger.warning(f"YouTube v{version} 다운로드 링크를 찾을 수 없습니다.")
                return None

            # APK 다운로드
            apk_path = self.apk_dir / f"youtube_{version}.apk"
            return self._download_file(download_link, apk_path)

        except Exception as e:
            self.logger.error(f"APKMirror 다운로드 실패: {e}")
            return None

    def _get_apkmirror_download_link(self, download_page_url: str) -> Optional[str]:
        """APKMirror 다운로드 페이지에서 실제 다운로드 링크 추출"""
        try:
            response = self.session.get(download_page_url, timeout=30)
            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.content, 'html.parser')

            # "Download APK" 버튼 찾기
            download_btn = soup.find('a', class_='accent_bg', string=re.compile('here', re.I))
            if download_btn and 'href' in download_btn.attrs:
                return "https://www.apkmirror.com" + download_btn['href']

            return None

        except Exception as e:
            self.logger.debug(f"다운로드 링크 추출 실패: {e}")
            return None

    def download_from_apkpure(self, version: str) -> Optional[Path]:
        """APKPure에서 특정 버전 다운로드 (폴백)"""
        try:
            self.logger.info(f"📥 APKPure에서 YouTube v{version} 다운로드 시도...")

            # APKPure 버전별 다운로드 URL
            version_url = f"https://d.apkpure.com/b/APK/com.google.android.youtube?version={version}"

            apk_path = self.apk_dir / f"youtube_{version}.apk"
            return self._download_file(version_url, apk_path)

        except Exception as e:
            self.logger.error(f"APKPure 다운로드 실패: {e}")
            return None

    def download_from_uptodown(self, version: str) -> Optional[Path]:
        """Uptodown에서 구버전 다운로드 (폴백)"""
        try:
            self.logger.info(f"📥 Uptodown에서 YouTube 다운로드 시도...")

            # Uptodown은 버전별 다운로드가 어려우므로 최신 호환 버전 다운로드
            download_url = "https://youtube.en.uptodown.com/android/download"

            apk_path = self.apk_dir / f"youtube_{version}.apk"
            return self._download_file(download_url, apk_path)

        except Exception as e:
            self.logger.error(f"Uptodown 다운로드 실패: {e}")
            return None

    def _download_file(self, url: str, dest_path: Path) -> Optional[Path]:
        """파일 다운로드 with progress"""
        try:
            self.logger.info(f"다운로드 중: {url}")

            response = self.session.get(url, stream=True, timeout=120)
            if response.status_code != 200:
                self.logger.warning(f"다운로드 실패: HTTP {response.status_code}")
                return None

            total_size = int(response.headers.get('content-length', 0))

            with open(dest_path, 'wb') as f:
                if total_size == 0:
                    f.write(response.content)
                else:
                    downloaded = 0
                    chunk_size = 8192
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            progress = (downloaded / total_size) * 100
                            if downloaded % (chunk_size * 100) == 0:
                                self.logger.debug(f"진행: {progress:.1f}% ({downloaded}/{total_size} bytes)")

            if dest_path.exists() and dest_path.stat().st_size > 1_000_000:  # 1MB 이상
                self.logger.info(f"✅ 다운로드 완료: {dest_path} ({dest_path.stat().st_size:,} bytes)")
                return dest_path
            else:
                self.logger.warning("다운로드된 파일이 너무 작습니다.")
                dest_path.unlink(missing_ok=True)
                return None

        except Exception as e:
            self.logger.error(f"파일 다운로드 오류: {e}")
            dest_path.unlink(missing_ok=True)
            return None

    def get_youtube_apk_for_sdk(self, sdk_version: int, force_download: bool = False) -> Optional[Path]:
        """SDK 버전에 맞는 YouTube APK 다운로드"""
        try:
            # 호환 YouTube 버전 결정
            youtube_version = self.get_compatible_youtube_version(sdk_version)
            self.logger.info(f"🎯 Android SDK {sdk_version}에 호환되는 YouTube 버전: v{youtube_version}")

            apk_path = self.apk_dir / f"youtube_{youtube_version}.apk"

            # 기존 APK 확인
            if not force_download and apk_path.exists():
                file_size = apk_path.stat().st_size
                if file_size > 10_000_000:  # 10MB 이상
                    self.logger.info(f"✅ 기존 APK 사용: {apk_path} ({file_size:,} bytes)")
                    return apk_path
                else:
                    self.logger.warning("기존 APK 파일이 손상되었을 수 있습니다. 다시 다운로드합니다.")
                    apk_path.unlink()

            # 다운로드 소스 시도
            sources = [
                ("APKMirror", lambda: self.download_from_apkmirror(youtube_version)),
                ("APKPure", lambda: self.download_from_apkpure(youtube_version)),
                ("Uptodown", lambda: self.download_from_uptodown(youtube_version)),
            ]

            for source_name, download_func in sources:
                self.logger.info(f"📥 {source_name}에서 다운로드 시도...")
                try:
                    result = download_func()
                    if result and result.exists():
                        self.logger.info(f"✅ {source_name}에서 다운로드 성공!")
                        return result
                except Exception as e:
                    self.logger.warning(f"{source_name} 실패: {e}")

                time.sleep(2)  # Rate limiting

            self.logger.error("❌ 모든 다운로드 소스 실패")
            return None

        except Exception as e:
            self.logger.error(f"YouTube APK 다운로드 실패: {e}")
            return None


def main():
    """테스트 실행"""
    from adapters.app_logger import AppLogger

    logger = AppLogger()
    downloader = YouTubeAPKVersionDownloader(logger)

    # Android 9 (SDK 28) 테스트
    sdk_version = 28
    print(f"\n{'='*60}")
    print(f"Android SDK {sdk_version}용 YouTube APK 다운로드 테스트")
    print(f"{'='*60}\n")

    apk_path = downloader.get_youtube_apk_for_sdk(sdk_version)

    if apk_path:
        print(f"\n{'='*60}")
        print(f"✅ 성공!")
        print(f"APK 경로: {apk_path}")
        print(f"파일 크기: {apk_path.stat().st_size:,} bytes")
        print(f"{'='*60}\n")
    else:
        print(f"\n{'='*60}")
        print(f"❌ 다운로드 실패")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
