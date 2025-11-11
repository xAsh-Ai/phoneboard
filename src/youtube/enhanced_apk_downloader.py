"""
Enhanced YouTube APK Downloader with multiple fallback strategies
Implements robust APK acquisition with automatic fallback mechanisms
"""

from __future__ import annotations
import os
import time
import requests
import subprocess
import hashlib
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import tempfile
import shutil
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup

from adapters.app_logger import AppLogger


class EnhancedAPKDownloader:
    """Enhanced YouTube APK downloader with multiple strategies"""

    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.apk_dir = Path("./apks")
        self.apk_dir.mkdir(exist_ok=True)
        self.session = requests.Session()

        # Enhanced headers to avoid bot detection
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,ko;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })

        # Comprehensive APK sources with priority
        self.sources = [
            {
                "name": "APKMirror",
                "type": "scrape",
                "base_url": "https://www.apkmirror.com",
                "search_url": "https://www.apkmirror.com/apk/google-inc/youtube/",
                "priority": 1
            },
            {
                "name": "APKPure",
                "type": "api",
                "api_url": "https://api.apkpure.com/v1/app_download",
                "fallback_url": "https://d.apkpure.com/b/APK/com.google.android.youtube?version=latest",
                "priority": 2
            },
            {
                "name": "APKCombo",
                "type": "scrape",
                "base_url": "https://apkcombo.com",
                "download_page": "https://apkcombo.com/youtube/com.google.android.youtube/download/apk",
                "priority": 3
            },
            {
                "name": "Uptodown",
                "type": "direct",
                "download_url": "https://youtube.en.uptodown.com/android/download",
                "priority": 4
            }
        ]

        # Cache for downloaded APKs
        self.cache_file = self.apk_dir / "apk_cache.json"
        self.load_cache()

    def load_cache(self):
        """Load APK download cache"""
        try:
            if self.cache_file.exists():
                with open(self.cache_file, 'r') as f:
                    self.cache = json.load(f)
            else:
                self.cache = {"downloads": [], "last_successful": None}
        except Exception:
            self.cache = {"downloads": [], "last_successful": None}

    def save_cache(self):
        """Save APK download cache"""
        try:
            with open(self.cache_file, 'w') as f:
                json.dump(self.cache, f, indent=2)
        except Exception as e:
            self.logger.debug(f"Cache save failed: {e}")

    def get_youtube_apk(self, force_download: bool = False) -> Optional[Path]:
        """Main method to get YouTube APK with all strategies"""
        try:
            apk_path = self.apk_dir / "youtube.apk"

            # Check existing APK
            if not force_download and apk_path.exists():
                if self._verify_apk(apk_path):
                    self.logger.info(f"✅ Using existing YouTube APK: {apk_path}")
                    return apk_path
                else:
                    self.logger.warning("⚠️ Existing APK invalid, downloading new one")
                    apk_path.unlink()

            self.logger.info("🚀 Starting enhanced APK download process...")

            # Try each source by priority
            sorted_sources = sorted(self.sources, key=lambda x: x['priority'])

            for source in sorted_sources:
                self.logger.info(f"📥 Trying {source['name']}...")

                try:
                    if source['type'] == 'scrape':
                        success = self._download_from_scrape(source)
                    elif source['type'] == 'api':
                        success = self._download_from_api(source)
                    elif source['type'] == 'direct':
                        success = self._download_direct(source)
                    else:
                        continue

                    if success and apk_path.exists():
                        if self._verify_apk(apk_path):
                            self.logger.info(f"✅ Successfully downloaded from {source['name']}")
                            self.cache['last_successful'] = source['name']
                            self.save_cache()
                            return apk_path
                        else:
                            apk_path.unlink()

                except Exception as e:
                    self.logger.debug(f"Failed {source['name']}: {e}")
                    continue

                time.sleep(2)  # Rate limiting

            # Last resort: check for APKs in common directories
            local_apk = self._find_local_apk()
            if local_apk:
                shutil.copy2(local_apk, apk_path)
                if self._verify_apk(apk_path):
                    self.logger.info(f"✅ Using local APK: {local_apk}")
                    return apk_path

            self.logger.error("❌ All download strategies failed")
            return None

        except Exception as e:
            self.logger.error(f"❌ APK acquisition failed: {e}")
            return None

    def _download_from_scrape(self, source: Dict) -> bool:
        """Download APK by scraping website"""
        try:
            if source['name'] == 'APKMirror':
                return self._download_from_apkmirror(source)
            elif source['name'] == 'APKCombo':
                return self._download_from_apkcombo(source)
            return False
        except Exception as e:
            self.logger.debug(f"Scrape failed: {e}")
            return False

    def _download_from_apkmirror(self, source: Dict) -> bool:
        """Download from APKMirror with page scraping"""
        try:
            # Get the main YouTube page
            response = self.session.get(source['search_url'], timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            # Find latest version link
            version_links = soup.find_all('a', class_='fontBlack')
            if not version_links:
                return False

            # Get the first (latest) version
            latest_link = version_links[0].get('href')
            if not latest_link:
                return False

            version_url = urljoin(source['base_url'], latest_link)

            # Get download page
            response = self.session.get(version_url, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            # Find download button
            download_button = soup.find('a', class_='downloadButton')
            if not download_button:
                return False

            download_link = download_button.get('href')
            if not download_link:
                return False

            final_url = urljoin(source['base_url'], download_link)

            # Download the APK
            return self._download_file(final_url)

        except Exception as e:
            self.logger.debug(f"APKMirror scrape failed: {e}")
            return False

    def _download_from_apkcombo(self, source: Dict) -> bool:
        """Download from APKCombo"""
        try:
            response = self.session.get(source['download_page'], timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            # Find download link
            download_links = soup.find_all('a', {'class': 'variant'})

            for link in download_links:
                href = link.get('href')
                if href and 'download' in href:
                    download_url = urljoin(source['base_url'], href)
                    if self._download_file(download_url):
                        return True

            return False

        except Exception as e:
            self.logger.debug(f"APKCombo failed: {e}")
            return False

    def _download_from_api(self, source: Dict) -> bool:
        """Download using API if available"""
        try:
            # Try direct fallback URL first (simpler)
            if 'fallback_url' in source:
                return self._download_file(source['fallback_url'])

            # API implementation would go here
            return False

        except Exception as e:
            self.logger.debug(f"API download failed: {e}")
            return False

    def _download_direct(self, source: Dict) -> bool:
        """Direct download from URL"""
        try:
            return self._download_file(source['download_url'])
        except Exception as e:
            self.logger.debug(f"Direct download failed: {e}")
            return False

    def _download_file(self, url: str) -> bool:
        """Download file from URL with progress tracking"""
        try:
            response = self.session.get(url, stream=True, timeout=30, allow_redirects=True)
            response.raise_for_status()

            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if 'text/html' in content_type:
                # Might need additional redirect handling
                return False

            # Get file size
            total_size = int(response.headers.get('content-length', 0))
            if total_size < 30 * 1024 * 1024:  # Less than 30MB
                self.logger.warning(f"File too small: {total_size} bytes")
                return False

            # Download to temp file first
            temp_file = self.apk_dir / "youtube_temp.apk"
            downloaded = 0

            with open(temp_file, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

                        # Progress update every 10MB
                        if downloaded % (10 * 1024 * 1024) == 0:
                            progress = (downloaded / total_size) * 100 if total_size > 0 else 0
                            self.logger.info(f"📥 Download progress: {progress:.1f}% ({downloaded // 1024 // 1024}MB)")

            # Verify and move
            if temp_file.stat().st_size >= 30 * 1024 * 1024:
                final_path = self.apk_dir / "youtube.apk"
                if final_path.exists():
                    final_path.unlink()
                temp_file.rename(final_path)

                self.logger.info(f"✅ Download complete: {final_path}")
                return True
            else:
                temp_file.unlink()
                return False

        except Exception as e:
            self.logger.debug(f"File download failed: {e}")
            return False

    def _verify_apk(self, apk_path: Path) -> bool:
        """Verify APK integrity"""
        try:
            if not apk_path.exists():
                return False

            # Check size
            size = apk_path.stat().st_size
            if size < 30 * 1024 * 1024:
                self.logger.warning(f"APK too small: {size} bytes")
                return False

            # Try to read APK headers
            with open(apk_path, 'rb') as f:
                header = f.read(4)
                if header != b'PK\x03\x04':  # ZIP/APK magic bytes
                    self.logger.warning("Invalid APK file format")
                    return False

            # Optional: verify with aapt
            try:
                result = subprocess.run(
                    ["aapt", "dump", "badging", str(apk_path)],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode == 0 and "com.google.android.youtube" in result.stdout:
                    self.logger.info("✅ APK verification passed")
                    return True
            except (FileNotFoundError, subprocess.TimeoutExpired):
                # aapt not available, basic check passed
                pass

            return True

        except Exception as e:
            self.logger.error(f"APK verification failed: {e}")
            return False

    def _find_local_apk(self) -> Optional[Path]:
        """Find YouTube APK in common local directories"""
        try:
            search_dirs = [
                Path.home() / "Downloads",
                Path.home() / "Desktop",
                Path("/sdcard/Download") if os.name != 'nt' else Path("C:/Users/Public/Downloads"),
                Path("./"),
                Path("../")
            ]

            for directory in search_dirs:
                if not directory.exists():
                    continue

                for apk_file in directory.glob("*youtube*.apk"):
                    if self._verify_apk(apk_file):
                        self.logger.info(f"📱 Found local APK: {apk_file}")
                        return apk_file

            return None

        except Exception as e:
            self.logger.debug(f"Local APK search failed: {e}")
            return None


def ensure_youtube_apk_ready(logger: AppLogger, force_download: bool = False) -> Optional[Path]:
    """Main function to ensure YouTube APK is ready"""
    downloader = EnhancedAPKDownloader(logger)
    return downloader.get_youtube_apk(force_download)


if __name__ == "__main__":
    from adapters.app_logger import AppLogger

    logger = AppLogger()
    print("🧪 Enhanced YouTube APK Downloader Test")
    print("=" * 60)

    apk_path = ensure_youtube_apk_ready(logger, force_download=False)

    if apk_path:
        print(f"✅ YouTube APK ready: {apk_path}")
        print(f"📊 Size: {apk_path.stat().st_size // 1024 // 1024}MB")
    else:
        print("❌ Failed to acquire YouTube APK")