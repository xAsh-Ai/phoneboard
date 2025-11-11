# YouTube APK 설치 솔루션 (Android 버전별)

## 문제 상황

현재 `apks/youtube.apk`는 **Android 12+ (SDK 32)** 용이어서 Android 9 (SDK 28) 디바이스에 설치 불가:

```
INSTALL_FAILED_OLDER_SDK: Requires newer sdk version #32 (current version is #28)
```

## 해결 방법

### 방법 1: 수동 다운로드 (권장) ⭐

**가장 빠르고 확실한 방법**입니다. 브라우저에서 직접 다운로드:

1. **APKMirror에서 다운로드** (가장 안전):
   - URL: https://www.apkmirror.com/apk/google-inc/youtube/youtube-18-05-40-release/
   - `YouTube 18.05.40` 버전 선택
   - **arm64-v8a** variant 다운로드
   - 다운로드한 파일을 `apks/youtube_18.05.40.apk`로 저장

2. **APKPure 모바일에서 다운로드**:
   - 모바일 URL: https://m.apkpure.com/youtube/com.google.android.youtube/download
   - 구버전 선택 또는 "호환 가능한 버전" 다운로드
   - 다운로드한 파일을 `apks/youtube.apk`로 저장

3. **Uptodown에서 다운로드**:
   - URL: https://youtube.en.uptodown.com/android/versions
   - 버전 목록에서 `18.05.40` 또는 비슷한 구버전 찾기
   - 다운로드 후 `apks/youtube_18.05.40.apk`로 저장

### 방법 2: Python 스크립트로 다운로드 페이지 열기

```bash
python download_youtube_apk_manual.py
```

브라우저에서 다운로드 페이지를 자동으로 열어줍니다.

### 방법 3: Google Play Store 사용 (디바이스가 구글 계정에 로그인된 경우)

```bash
# Play Store에서 YouTube 열기
adb -s <device_id> shell am start -a android.intent.action.VIEW -d "market://details?id=com.google.android.youtube"
```

수동으로 "설치" 버튼 클릭 (자동화 어려움)

## Android 버전별 호환 YouTube 버전

| Android 버전 | SDK | 권장 YouTube 버전 |
|-------------|-----|-----------------|
| Android 5.0-5.1 | 21-22 | 15.43.32 |
| Android 6.0 | 23 | 16.50.37 |
| Android 7.0-7.1 | 24-25 | 17.49.37 |
| **Android 8.0-9.0** | **26-28** | **18.05.40** ⭐ |
| Android 10-11 | 29-30 | 18.45.43 |
| Android 12-12L | 31-32 | 19.01.33 |
| Android 13+ | 33+ | 19.16.39+ |

## APK 설치 방법

### 단일 디바이스에 설치

```bash
adb -s 988919484344525849 install -r "apks/youtube_18.05.40.apk"
```

### Python으로 설치

```python
from phoneboard_manager import PhoneBoardManager
from adapters.app_logger import AppLogger

logger = AppLogger()
phoneboard = PhoneBoardManager(logger)

# 단일 디바이스
phoneboard.install_youtube_apk_to_device(
    "988919484344525849",
    "apks/youtube_18.05.40.apk"
)

# 전체 디바이스
phoneboard.install_youtube_to_all_devices("apks/youtube_18.05.40.apk")
```

### 자동 설치 스크립트

```bash
# 모든 디바이스에 YouTube 설치
python test_auto_youtube_install.py
```

## 트러블슈팅

### 문제 1: "INSTALL_FAILED_OLDER_SDK"

**원인**: APK가 디바이스 Android 버전보다 높은 SDK를 요구

**해결**:
1. 디바이스 SDK 버전 확인:
   ```bash
   adb -s <device_id> shell getprop ro.build.version.sdk
   ```
2. 위 표에서 호환 YouTube 버전 확인
3. 해당 버전 다운로드 및 설치

### 문제 2: "INSTALL_FAILED_UPDATE_INCOMPATIBLE"

**원인**: 기존 YouTube와 서명이 다름

**해결**:
```bash
# 기존 YouTube 완전 제거 후 재설치
adb -s <device_id> shell pm uninstall com.google.android.youtube
adb -s <device_id> install "apks/youtube_18.05.40.apk"
```

### 문제 3: APK 다운로드 실패 (403 Forbidden, 봇 방지)

**원인**: APK 사이트들의 봇 방지 기능

**해결**:
- **방법 1 (권장)**: 브라우저에서 수동 다운로드
- **방법 2**: VPN 사용 후 다운로드
- **방법 3**: Playwright/Selenium으로 브라우저 자동화
- **방법 4**: APK를 USB로 디바이스에 직접 복사

### 문제 4: 다운로드한 APK가 손상됨

**확인**:
```bash
# APK 파일 크기 확인 (최소 30MB 이상이어야 함)
dir apks\youtube_18.05.40.apk
```

**해결**: 다른 소스에서 다시 다운로드

## 자동화 개선 방안

### 현재 제한사항
- ❌ APK 다운로드 사이트들이 봇 방지 강화
- ❌ 버전별 직접 다운로드 링크가 자주 변경됨
- ❌ 403 Forbidden 오류 빈번

### 개선 방향

#### 1. Playwright 브라우저 자동화
```python
from playwright.sync_api import sync_playwright

def download_with_browser(version="18.05.40"):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        # APKMirror 접속
        page.goto(f"https://www.apkmirror.com/apk/google-inc/youtube/youtube-{version.replace('.', '-')}-release/")

        # arm64-v8a variant 찾기
        page.click("text=arm64-v8a")

        # 다운로드 버튼 클릭
        with page.expect_download() as download_info:
            page.click("text=Download APK")

        download = download_info.value
        download.save_as("apks/youtube_{version}.apk")

        browser.close()
```

#### 2. APK 캐시 서버 구축
- 자주 사용하는 YouTube 버전들을 로컬 서버에 캐시
- 네트워크 폴더 또는 클라우드 스토리지 활용

#### 3. APK 버전 매핑 데이터베이스
```python
APK_CACHE = {
    "18.05.40": {
        "url": "https://...",  # 검증된 다운로드 URL
        "md5": "abc123...",
        "size": 45000000,
        "compatible_sdk": [26, 27, 28]
    }
}
```

## 추천 워크플로우

### 초기 설정 (1회)
1. `apks/` 폴더에 YouTube 18.05.40 수동 다운로드
2. MD5 체크섬 저장
3. 버전 검증

### 운영 (자동)
1. 디바이스 SDK 버전 자동 감지
2. 캐시된 APK 사용
3. 검증 후 설치

## 참고 링크

- [APKMirror YouTube](https://www.apkmirror.com/apk/google-inc/youtube/)
- [APKPure YouTube](https://apkpure.com/youtube/com.google.android.youtube)
- [Uptodown YouTube](https://youtube.en.uptodown.com/android)
- [Android SDK Versions](https://developer.android.com/tools/releases/platforms)

## 현재 프로젝트 파일

- `youtube_apk_version_downloader.py` - SDK 버전별 YouTube 다운로더 (봇 방지로 현재 작동 안 함)
- `download_youtube_apk_manual.py` - 수동 다운로드 가이드 (브라우저에서 페이지 열기)
- `enhanced_apk_downloader.py` - 강화된 APK 다운로더 (여러 소스 시도)
- `youtube_apk_auto_installer.py` - 완전 자동 설치 시스템

## 결론

**현재 가장 실용적인 방법**:
1. 브라우저에서 APKMirror로 이동
2. YouTube 18.05.40 (arm64-v8a) 수동 다운로드
3. `apks/youtube_18.05.40.apk`로 저장
4. ADB 또는 Python 스크립트로 설치

**장기적 해결책**:
- Playwright 브라우저 자동화 구현
- 또는 검증된 APK를 로컬 캐시에 보관
