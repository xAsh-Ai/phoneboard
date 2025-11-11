"""
NekoBox APK Downloader for Android devices
간단한 NekoBox APK 다운로드 및 설치 도구
"""

import requests
import os
from pathlib import Path


def download_nekobox_apk():
    """NekoBox APK 다운로드"""
    apk_dir = Path("./apks")
    apk_dir.mkdir(exist_ok=True)
    
    apk_path = apk_dir / "nekobox-1.4.0.apk"
    
    # NekoBox 1.4.0 실제 다운로드 URL (ARM64 아키텍처용)
    download_url = "https://github.com/MatsuriDayo/NekoBoxForAndroid/releases/download/1.4.0/NekoBox-1.4.0-arm64-v8a.apk"
    apk_path = apk_dir / "NekoBox-1.4.0-arm64-v8a.apk"
    
    print("🚀 NekoBox APK 다운로드 시작...")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    print(f"📥 다운로드 중: {download_url}")
    
    try:
        response = requests.get(download_url, headers=headers, stream=True, timeout=60)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(apk_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    
                    if total_size > 0 and downloaded % (512 * 1024) == 0:  # 매 512KB마다 업데이트
                        progress = (downloaded / total_size) * 100
                        print(f"\r📊 진행률: {progress:.1f}% ({downloaded // 1024 // 1024}MB/{total_size // 1024 // 1024}MB)", end='')
        
        print(f"\n✅ 다운로드 완료: {apk_path}")
        print(f"📊 파일 크기: {apk_path.stat().st_size // 1024 // 1024}MB")
        
        return apk_path
        
    except Exception as e:
        print(f"\n❌ 다운로드 실패: {e}")
        if apk_path.exists():
            apk_path.unlink()  # 실패한 파일 삭제
        return None


def install_nekobox_to_device(device_id: str, apk_path: Path):
    """특정 디바이스에 NekoBox APK 설치"""
    import subprocess
    
    print(f"📱 디바이스 {device_id}에 NekoBox 설치 중...")
    
    try:
        # APK 설치
        result = subprocess.run([
            'adb', '-s', device_id, 'install', '-r', str(apk_path)
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print(f"✅ NekoBox 설치 완료!")
            print("📋 설치 상세:")
            print(result.stdout)
            return True
        else:
            print(f"❌ 설치 실패:")
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"❌ 설치 오류: {e}")
        return False


def main():
    """메인 실행 함수"""
    device_id = "98895a463343344756"
    
    print("🎯 NekoBox APK 다운로드 및 설치")
    print("=" * 50)
    
    # 1. APK 다운로드
    apk_path = download_nekobox_apk()
    if not apk_path:
        print("❌ APK 다운로드 실패")
        return
    
    # 2. 디바이스에 설치
    success = install_nekobox_to_device(device_id, apk_path)
    
    if success:
        print(f"\n🎉 NekoBox 설치 완료!")
        print(f"📱 디바이스: {device_id}")
        print(f"📦 APK: {apk_path}")
    else:
        print(f"\n💔 설치 실패")


if __name__ == "__main__":
    main()
