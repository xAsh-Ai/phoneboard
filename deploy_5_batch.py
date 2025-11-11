"""
5개 단위 배치 배포 스크립트
검증된 방법: batch_deployer.py 사용 + 디스플레이 설정 표준화
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.nekobox.deployment.batch_deployer import BatchNekoBoxDeployment

def parse_ip_file(ip_file_path):
    """ip.txt 파싱"""
    proxies = []
    with open(ip_file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            # 빈 줄이나 헤더 건너뛰기
            if not line or line.startswith('ip') or 'port' in line.lower():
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

    return proxies

def main():
    """5개 단위 배치 배포"""

    print("=" * 60)
    print("5개 단위 배치 배포 (검증된 방법)")
    print("=" * 60)

    deployer = BatchNekoBoxDeployment()

    # 1. 연결된 기기 확인
    devices = deployer.get_connected_devices()
    if not devices:
        print("[ERROR] 연결된 기기가 없습니다!")
        return

    print(f"\n[INFO] {len(devices)}개 기기 감지됨:")
    for i, device_id in enumerate(devices, 1):
        print(f"  {i}. {device_id}")

    # 2. ip.txt에서 프록시 정보 읽기
    ip_file = Path("ip.txt")
    if not ip_file.exists():
        print(f"[ERROR] {ip_file} 파일이 없습니다!")
        return

    proxies = parse_ip_file(ip_file)
    print(f"\n[INFO] {len(proxies)}개 프록시 로드됨")

    if len(proxies) < len(devices):
        print(f"[WARNING] 프록시가 부족합니다! ({len(proxies)} < {len(devices)})")
        return

    # 3. 5개 단위로 배치 분할
    batch_size = 5
    total_batches = (len(devices) + batch_size - 1) // batch_size  # 올림

    print(f"\n[INFO] 총 {total_batches}개 배치로 분할 (배치당 최대 {batch_size}개)")
    print()

    all_results = []

    for batch_num in range(total_batches):
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, len(devices))
        batch_devices = devices[start_idx:end_idx]

        print("\n" + "=" * 60)
        print(f"배치 {batch_num + 1}/{total_batches}: {len(batch_devices)}개 기기")
        print("=" * 60)

        for i, device_id in enumerate(batch_devices):
            device_idx = start_idx + i
            proxy = proxies[device_idx]

            print(f"\n[{device_idx + 1}/{len(devices)}] {device_id}")
            print(f"  프록시: {proxy['server']}:{proxy['port']}")
            print(f"  계정: {proxy['username']}")

            # 배포 실행
            result = deployer.deploy_to_single_device(device_id, proxy)
            all_results.append(result)

        # 배치 완료 후 잠시 대기
        if batch_num < total_batches - 1:
            print(f"\n[INFO] 배치 {batch_num + 1} 완료. 다음 배치 시작 전 5초 대기...")
            import time
            time.sleep(5)

    # 4. 전체 결과 요약
    print("\n\n" + "=" * 60)
    print("전체 배포 결과")
    print("=" * 60)
    deployer.print_summary(all_results)

if __name__ == "__main__":
    main()
