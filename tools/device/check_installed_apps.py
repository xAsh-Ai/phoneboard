"""
디바이스에 설치된 모든 앱 확인
"""

import subprocess

def main():
    # 디바이스 목록
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
    lines = result.stdout.strip().split('\n')[1:]
    devices = [line.split('\t')[0] for line in lines if '\tdevice' in line]

    if not devices:
        print("디바이스가 없습니다!")
        return

    device_id = devices[0]
    print(f"디바이스: {device_id}\n")

    # 모든 설치된 패키지 확인
    print("[1] 설치된 모든 VPN 관련 앱 검색 중...")
    result = subprocess.run(
        ["adb", "-s", device_id, "shell", "pm", "list", "packages"],
        capture_output=True,
        text=True,
        timeout=30
    )

    if result.returncode == 0:
        packages = result.stdout.strip().split('\n')

        # VPN 관련 키워드
        vpn_keywords = ['vpn', 'proxy', 'neko', 'v2ray', 'shadowsocks', 'clash', 'surfboard']

        vpn_apps = []
        for package in packages:
            package_name = package.replace('package:', '').strip()
            for keyword in vpn_keywords:
                if keyword.lower() in package_name.lower():
                    vpn_apps.append(package_name)
                    break

        if vpn_apps:
            print(f"\n발견된 VPN/프록시 앱 ({len(vpn_apps)}개):")
            for app in vpn_apps:
                print(f"  ✅ {app}")
        else:
            print("\n❌ VPN/프록시 앱이 설치되어 있지 않습니다!")
            print("\n설치 가능한 VPN 앱:")
            print("  1. NekoBox (moe.nb4a)")
            print("  2. v2rayNG (com.v2ray.ang)")
            print("  3. Clash for Android (com.github.kr328.clash)")
            print("\n설치 명령:")
            print(f"  adb -s {device_id} install <앱.apk>")

        # moe.nb4a 패키지 특별 확인
        print("\n[2] moe.nb4a 패키지 확인...")
        if any('moe.nb4a' in pkg for pkg in packages):
            print("  ✅ NekoBox (moe.nb4a) 설치됨")

            # Activity 정보 확인
            print("\n[3] NekoBox Activity 정보 확인...")
            result = subprocess.run(
                ["adb", "-s", device_id, "shell", "dumpsys", "package", "moe.nb4a"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                # Activity 이름 찾기
                lines = result.stdout.split('\n')
                for line in lines:
                    if 'Activity' in line and 'moe.nb4a' in line:
                        print(f"  {line.strip()}")
        else:
            print("  ❌ NekoBox (moe.nb4a) 미설치")
            print("\n해결 방법:")
            print("  1. NekoBox APK 다운로드")
            print("     - https://github.com/MatsuriDayo/NekoBoxForAndroid/releases")
            print("  2. 설치:")
            print(f"     adb -s {device_id} install NekoBox.apk")

    else:
        print(f"❌ 패키지 목록 가져오기 실패: {result.stderr}")

if __name__ == "__main__":
    main()
