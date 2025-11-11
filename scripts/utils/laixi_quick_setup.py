#!/usr/bin/env python3
"""
Laixi Google 로그인 자동화 - 빠른 설정 마법사

이 스크립트는 테스트를 위한 설정을 대화형으로 안내합니다.
"""

import subprocess
import json
from pathlib import Path
from typing import Optional, Dict

def run_adb_command(cmd: str) -> str:
    """ADB 명령 실행 및 결과 반환"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip()
    except Exception as e:
        return f"오류: {e}"

def get_adb_devices() -> Dict[str, str]:
    """연결된 ADB 디바이스 목록 반환"""
    output = run_adb_command("adb devices")
    devices = {}
    
    for line in output.split('\n')[1:]:
        line = line.strip()
        if line and '\t' in line:
            device_id, status = line.split('\t')
            if status == 'device':
                devices[device_id] = status
    
    return devices

def get_laixi_devices() -> Dict[str, str]:
    """Laixi API에서 디바이스 목록 반환"""
    try:
        from src.laixi.laixi_api_client import LaixiAPIClient
        
        client = LaixiAPIClient()
        if not client.is_available():
            return {}
        
        devices = client.list_devices()
        return {d.get('name'): d.get('id') for d in devices}
    except Exception as e:
        print(f"Laixi 디바이스 조회 오류: {e}")
        return {}

def select_adb_device() -> Optional[str]:
    """ADB 디바이스 선택"""
    devices = get_adb_devices()
    
    if not devices:
        print("❌ 연결된 ADB 디바이스가 없습니다.")
        print("\n다음을 확인하세요:")
        print("1. USB로 Android 디바이스 연결")
        print("2. USB 디버깅 활성화")
        print("3. adb devices 명령으로 확인: adb devices")
        return None
    
    print("\n📱 연결된 ADB 디바이스:")
    for i, device_id in enumerate(devices.keys(), 1):
        print(f"  {i}. {device_id}")
    
    while True:
        try:
            choice = input(f"\n선택 (1-{len(devices)}): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(devices):
                device_id = list(devices.keys())[idx]
                print(f"✓ 선택됨: {device_id}")
                return device_id
        except ValueError:
            pass
        
        print("다시 선택해주세요.")

def select_laixi_device() -> Optional[str]:
    """Laixi 디바이스 선택"""
    devices = get_laixi_devices()
    
    if not devices:
        print("\n⚠️  Laixi 디바이스를 찾을 수 없습니다.")
        print("계속하려면 Laixi 앱을 실행하고 다시 시도하세요.")
        return None
    
    print("\n📱 Laixi 디바이스:")
    for i, (name, device_id) in enumerate(devices.items(), 1):
        print(f"  {i}. {name} ({device_id})")
    
    while True:
        try:
            choice = input(f"\n선택 (1-{len(devices)}): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(devices):
                device_name = list(devices.keys())[idx]
                print(f"✓ 선택됨: {device_name}")
                return device_name
        except ValueError:
            pass
        
        print("다시 선택해주세요.")

def get_google_credentials() -> Optional[Dict[str, str]]:
    """Google 계정 정보 입력"""
    print("\n🔐 Google 계정 정보 입력")
    
    email = input("이메일: ").strip()
    if not email or '@' not in email:
        print("❌ 유효한 이메일을 입력하세요.")
        return None
    
    password = input("비밀번호: ").strip()
    if not password:
        print("❌ 비밀번호를 입력하세요.")
        return None
    
    # 확인
    print(f"\n입력된 정보:")
    print(f"  이메일: {email}")
    print(f"  비밀번호: {'*' * len(password)}")
    
    confirm = input("\n맞습니까? (y/n): ").strip().lower()
    if confirm == 'y':
        return {
            'email': email,
            'password': password
        }
    
    return None

def generate_config() -> Dict[str, any]:
    """설정 생성"""
    print("\n" + "=" * 60)
    print("Laixi Google 로그인 자동화 - 설정 마법사")
    print("=" * 60)
    
    # 1. ADB 디바이스
    print("\n1️⃣  ADB 디바이스 선택")
    adb_device = select_adb_device()
    if not adb_device:
        return None
    
    # 2. Laixi 디바이스
    print("\n2️⃣  Laixi 디바이스 선택 (선택사항)")
    laixi_device = select_laixi_device()
    
    # 3. Google 계정
    print("\n3️⃣  Google 계정 정보")
    credentials = get_google_credentials()
    if not credentials:
        return None
    
    # 4. 전략 선택
    print("\n4️⃣  자동화 전략 선택")
    print("  1. Laixi 우선 (Laixi 실패 시 ADB 폴백)")
    print("  2. ADB 우선 (ADB 실패 시 Laixi 폴백)")
    
    while True:
        strategy = input("\n선택 (1-2): ").strip()
        if strategy in ['1', '2']:
            use_laixi_primary = strategy == '1'
            strategy_name = "laixi_primary" if use_laixi_primary else "adb_primary"
            print(f"✓ 전략 선택됨: {strategy_name}")
            break
    
    # 설정 생성
    config = {
        'device_id': adb_device,
        'laixi_device_name': laixi_device or "Device-1",
        'google_email': credentials['email'],
        'google_password': credentials['password'],
        'use_laixi_primary': use_laixi_primary,
        'enable_hybrid': True
    }
    
    return config

def save_config(config: Dict) -> bool:
    """설정 저장"""
    config_path = Path("config/laixi_google_login_config.json")
    config_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        
        print(f"\n✓ 설정 저장됨: {config_path}")
        return True
    except Exception as e:
        print(f"\n❌ 설정 저장 실패: {e}")
        return False

def show_next_steps(config: Dict):
    """다음 단계 안내"""
    print("\n" + "=" * 60)
    print("✓ 설정 완료!")
    print("=" * 60)
    
    print("\n다음 단계:")
    print("1. 테스트 스크립트 실행:")
    print("   python test_laixi_hybrid_login.py")
    
    print("\n2. 또는 수동으로 설정 파일을 수정하여 실행:")
    print(f"   config/laixi_google_login_config.json")
    
    print("\n3. 결과 확인:")
    print("   - 스크린샷: screenshots/hybrid_login/")
    print("   - JSON 결과: test_results/laixi_hybrid_login_results.json")
    
    print("\n4. 상세 가이드:")
    print("   LAIXI_GOOGLE_LOGIN_GUIDE.md 참조")
    
    print("\n설정된 정보:")
    print(f"  ADB 디바이스: {config['device_id']}")
    print(f"  Laixi 디바이스: {config['laixi_device_name']}")
    print(f"  Google 이메일: {config['google_email']}")
    print(f"  전략: {'Laixi 우선' if config['use_laixi_primary'] else 'ADB 우선'}")

def main():
    """메인"""
    try:
        config = generate_config()
        
        if config:
            if save_config(config):
                show_next_steps(config)
                print("\n✓ 설정 완료!\n")
                return 0
    
    except KeyboardInterrupt:
        print("\n\n취소됨.")
        return 1
    except Exception as e:
        print(f"\n❌ 오류: {e}")
        return 1

if __name__ == "__main__":
    import sys
    sys.exit(main())
