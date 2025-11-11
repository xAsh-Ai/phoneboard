#!/usr/bin/env python3
"""
Manual YouTube APK downloader for Android 9

간단하게 수동으로 다운로드할 수 있는 가이드와
직접 다운로드 가능한 안정적인 소스를 제공합니다.
"""

import webbrowser
import time
from pathlib import Path


def open_download_pages():
    """다운로드 페이지들을 브라우저에서 엽니다"""

    print("="*70)
    print("YouTube APK 수동 다운로드 가이드")
    print("Android 9 (SDK 28) 호환 버전: YouTube v18.05.40")
    print("="*70)
    print()

    urls = [
        {
            "name": "APKMirror - YouTube 18.05.40 (arm64-v8a)",
            "url": "https://www.apkmirror.com/apk/google-inc/youtube/youtube-18-05-40-release/youtube-18-05-40-android-apk-download/",
            "instructions": [
                "1. 페이지에서 'Download APK' 버튼 클릭",
                "2. 'arm64-v8a' variant 선택 (또는 nodpi universal)",
                "3. 다운로드한 APK를 이 폴더에 저장: apks/youtube_18.05.40.apk"
            ]
        },
        {
            "name": "APKPure - YouTube (최신 호환 버전)",
            "url": "https://m.apkpure.com/youtube/com.google.android.youtube/download",
            "instructions": [
                "1. 페이지에서 'Download APK' 버튼 클릭",
                "2. 다운로드한 APK를 이 폴더에 저장: apks/youtube.apk"
            ]
        },
        {
            "name": "Uptodown - YouTube 구버전",
            "url": "https://youtube.en.uptodown.com/android/versions",
            "instructions": [
                "1. 버전 목록에서 '18.05.40' 또는 비슷한 구버전 찾기",
                "2. 'Download' 버튼 클릭",
                "3. 다운로드한 APK를 이 폴더에 저장: apks/youtube_18.05.40.apk"
            ]
        }
    ]

    apks_dir = Path("./apks")
    apks_dir.mkdir(exist_ok=True)

    for i, source in enumerate(urls, 1):
        print(f"\n[옵션 {i}] {source['name']}")
        print(f"URL: {source['url']}")
        print("\n다운로드 방법:")
        for instruction in source['instructions']:
            print(f"  {instruction}")
        print()

    print("="*70)
    choice = input("\n브라우저에서 열려면 옵션 번호를 입력하세요 (1-3) [Enter=모두 열기]: ").strip()

    if choice == "":
        print("\n모든 다운로드 페이지를 브라우저에서 엽니다...")
        for source in urls:
            webbrowser.open(source['url'])
            time.sleep(1)
    elif choice.isdigit() and 1 <= int(choice) <= 3:
        selected = urls[int(choice) - 1]
        print(f"\n{selected['name']} 페이지를 브라우저에서 엽니다...")
        webbrowser.open(selected['url'])
    else:
        print("잘못된 입력입니다.")
        return

    print("\n✅ 브라우저에서 페이지가 열렸습니다!")
    print("\n다운로드 후 apks/ 폴더에 파일이 있는지 확인하세요:")
    print(f"  - {apks_dir.absolute()}\\youtube_18.05.40.apk")
    print(f"  - 또는 {apks_dir.absolute()}\\youtube.apk")
    print()
    print("다운로드 완료 후 다음 명령어로 설치:")
    print("  python -c \"from phoneboard_manager import PhoneBoardManager; from adapters.app_logger import AppLogger; pm = PhoneBoardManager(AppLogger()); pm.install_youtube_apk_to_device('988919484344525849', 'apks/youtube_18.05.40.apk')\"")
    print()


if __name__ == "__main__":
    open_download_pages()
