"""
Quick script to run batch deployment
16개 기기에 실제 NekoBox 프로필 배포
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.nekobox.deployment.batch_deployer import BatchNekoBoxDeployment

def main():
    """16개 기기에 배치 배포"""

    # IP 정보는 ip.txt에서 자동으로 읽어옴
    print("=" * 60)
    print("16개 기기 배치 배포 시작")
    print("=" * 60)

    deployer = BatchNekoBoxDeployment()

    # 연결된 기기 확인
    devices = deployer.get_connected_devices()

    if not devices:
        print("[ERROR] 연결된 기기가 없습니다!")
        return

    print(f"\n[INFO] {len(devices)}개 기기 감지됨:")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    # ip.txt에서 프록시 정보 읽기
    ip_file = Path("ip.txt")
    if not ip_file.exists():
        print(f"[ERROR] {ip_file} 파일이 없습니다!")
        return

    # 첫 번째 프록시로 테스트 (나중에 각 기기마다 다른 프록시 할당 가능)
    lines = ip_file.read_text(encoding='utf-8').strip().split('\n')
    if not lines:
        print("[ERROR] ip.txt가 비어있습니다!")
        return

    # ip.txt 파싱 (헤더와 빈 줄 제외)
    proxies = []
    for line in lines:
        line = line.strip()
        # 빈 줄이나 헤더 건너뛰기
        if not line or line.startswith('ip') or 'port' in line:
            continue

        parts = line.split()
        if len(parts) >= 4:
            try:
                proxies.append({
                    'server': parts[0],
                    'port': int(parts[1]),
                    'username': parts[2],
                    'password': parts[3]
                })
            except ValueError:
                continue

    print(f"\n[INFO] {len(proxies)}개 프록시 파싱 완료")

    # 각 기기에 순차적으로 배포
    print("\n" + "=" * 60)
    print("순차 배포 모드 (Sequential) - 안전하고 확실한 방법")
    print("=" * 60)

    results = []

    for i, device_id in enumerate(devices):
        # 프록시 할당
        if i < len(proxies):
            profile_config = proxies[i]
        else:
            print(f"[WARN] Not enough proxies for device {i+1}, skipping...")
            continue

        print(f"\n[{i+1}/{len(devices)}] 배포 중: {device_id}")
        print(f"  프록시: {profile_config['server']}:{profile_config['port']}")

        result = deployer.deploy_to_single_device(device_id, profile_config)
        results.append(result)

    # 결과 요약
    deployer.print_summary(results)

if __name__ == "__main__":
    main()
