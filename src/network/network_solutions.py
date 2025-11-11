"""
PhoneBoard 네트워크 연결 해결 방법들
"""

import subprocess
import time
from pathlib import Path

class NetworkSolutionManager:
    """네트워크 연결 해결 방법 관리자"""
    
    def __init__(self):
        self.adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        self.device_ids = [
            '988919484344525849', '98891a424446354950', '988954364953444545',
            '98895a375353353938', '98895a45475043504e', '98895a45554b325652',
            '98895a463343344756', '98896a33495647535a', '98899a44503039374d',
            '9889db45464e485044', '988a1b325757493438', '988a1b33474d505058',
            '988b19394652323039', '988b5a305a48415330', '988b5a364e3737435a',
            '988b5c353651394242'
        ]
    
    def enable_mobile_data_all_devices(self):
        """모든 디바이스에서 모바일 데이터 강제 활성화"""
        print("📱 모든 디바이스 모바일 데이터 활성화 시작...")
        
        success_count = 0
        
        for i, device_id in enumerate(self.device_ids, 1):
            print(f"\n📍 [{i}/16] {device_id} 모바일 데이터 설정...")
            
            commands = [
                # 모바일 데이터 활성화
                ["shell", "svc", "data", "enable"],
                # WiFi 비활성화 (모바일 데이터 우선 사용)
                ["shell", "svc", "wifi", "disable"],
                # 네트워크 상태 확인
                ["shell", "dumpsys", "connectivity"],
                # 데이터 사용 제한 해제
                ["shell", "cmd", "netpolicy", "set", "restrict-background", "false"]
            ]
            
            device_success = True
            for cmd in commands:
                try:
                    result = subprocess.run([self.adb_path, "-s", device_id] + cmd, 
                                          capture_output=True, text=True, timeout=10)
                    if result.returncode != 0:
                        print(f"⚠️ {device_id} 명령 실패: {' '.join(cmd)}")
                        device_success = False
                except Exception as e:
                    print(f"❌ {device_id} 오류: {e}")
                    device_success = False
                    break
            
            if device_success:
                print(f"✅ {device_id} 모바일 데이터 활성화 완료")
                success_count += 1
            else:
                print(f"❌ {device_id} 모바일 데이터 활성화 실패")
            
            time.sleep(1)  # 디바이스 간 간격
        
        print(f"\n📊 모바일 데이터 활성화 결과: {success_count}/16 성공")
        return success_count
    
    def test_internet_connectivity(self):
        """인터넷 연결 테스트"""
        print("🌐 인터넷 연결 테스트 시작...")
        
        test_urls = [
            "8.8.8.8",  # Google DNS
            "google.com",
            "youtube.com"
        ]
        
        connected_devices = 0
        
        for device_id in self.device_ids:
            print(f"🔍 {device_id} 연결 테스트...")
            
            device_connected = False
            for url in test_urls:
                try:
                    result = subprocess.run([
                        self.adb_path, "-s", device_id,
                        "shell", "ping", "-c", "1", "-W", "5", url
                    ], capture_output=True, text=True, timeout=10)
                    
                    if result.returncode == 0:
                        print(f"✅ {device_id} → {url} 연결 성공")
                        device_connected = True
                        break
                    else:
                        print(f"❌ {device_id} → {url} 연결 실패")
                        
                except Exception as e:
                    print(f"⚠️ {device_id} → {url} 테스트 오류: {e}")
            
            if device_connected:
                connected_devices += 1
        
        print(f"\n📊 인터넷 연결 테스트 결과: {connected_devices}/16 연결됨")
        return connected_devices
    
    def setup_usb_tethering_method(self):
        """USB 테더링 방법 (Windows ICS 완성)"""
        print("🔌 USB 테더링 설정 가이드...")
        
        print("""
🔧 USB 테더링을 통한 인터넷 공유 설정:

1️⃣ **USB 역방향 테더링 활성화**:
   - 각 디바이스에서 실행: adb shell svc usb setFunctions rndis
   
2️⃣ **Windows 네트워크 어댑터 확인**:
   - 제어판 → 네트워크 및 인터넷 → 네트워크 연결
   - "Remote NDIS" 어댑터들이 나타나는지 확인
   
3️⃣ **인터넷 연결 공유 설정**:
   - 이더넷 연결 우클릭 → 속성
   - 공유 탭 → "다른 네트워크 사용자가 이 컴퓨터의 인터넷 연결을 통해 연결할 수 있도록 허용" 체크
   - 홈 네트워킹 연결에서 Remote NDIS 어댑터 선택
   
4️⃣ **IP 설정 확인**:
   - 각 Remote NDIS 어댑터의 IP가 192.168.137.x 대역으로 설정되는지 확인
        """)
        
        # 실제 USB 테더링 명령 실행
        print("\n🚀 USB 테더링 명령 실행 중...")
        for device_id in self.device_ids:
            try:
                subprocess.run([
                    self.adb_path, "-s", device_id,
                    "shell", "svc", "usb", "setFunctions", "rndis"
                ], capture_output=True, timeout=5)
                print(f"✅ {device_id} USB 테더링 활성화")
            except:
                print(f"❌ {device_id} USB 테더링 실패")
    
    def recommend_hardware_solutions(self):
        """하드웨어 기반 해결책 추천"""
        print("""
🛒 **하드웨어 기반 해결책**:

1️⃣ **USB WiFi 어댑터** (즉시 해결, ~3만원):
   - 추천: TP-Link AC600T2U, ASUS USB-AC53 Nano
   - 장점: 즉시 WiFi 핫스팟 생성 가능
   - 단점: 16대 동시 연결 시 대역폭 제한
   
2️⃣ **전용 WiFi 라우터** (완전 해결, ~10만원):
   - 추천: ASUS AX1800, TP-Link Archer AX20
   - 장점: 안정적, 전문적 네트워크 관리 가능
   - 단점: 추가 설치 및 설정 필요
   
3️⃣ **USB 허브 + 이더넷 어댑터** (~5만원):
   - 각 디바이스에 USB-이더넷 어댑터 연결
   - 네트워크 스위치를 통한 유선 연결
   - 장점: 가장 안정적, 속도 빠름
   - 단점: 케이블 관리 복잡
        """)
    
    def setup_software_solutions(self):
        """소프트웨어 기반 해결책"""
        print("""
💻 **소프트웨어 기반 해결책**:

1️⃣ **Connectify Hotspot** (유료, ~$35):
   - Windows에서 WiFi 핫스팟 생성
   - 명령어: 자동 설치 및 설정
   
2️⃣ **Virtual Router Plus** (무료):
   - 오픈소스 WiFi 핫스팟 도구
   - 명령어: netsh wlan set hostednetwork
   
3️⃣ **MyPublicWiFi** (무료):
   - 간단한 WiFi 공유 도구
   - 방화벽 및 URL 차단 기능 포함
        """)

def main():
    print("🌐 PhoneBoard 네트워크 해결 방법 가이드")
    print("=" * 50)
    
    manager = NetworkSolutionManager()
    
    while True:
        print("""
선택하세요:
1. 모바일 데이터 강제 활성화 (즉시 실행)
2. 인터넷 연결 테스트
3. USB 테더링 설정 가이드
4. 하드웨어 해결책 추천
5. 소프트웨어 해결책 추천
6. 종료
        """)
        
        choice = input("선택 (1-6): ").strip()
        
        if choice == "1":
            manager.enable_mobile_data_all_devices()
        elif choice == "2":
            manager.test_internet_connectivity()
        elif choice == "3":
            manager.setup_usb_tethering_method()
        elif choice == "4":
            manager.recommend_hardware_solutions()
        elif choice == "5":
            manager.setup_software_solutions()
        elif choice == "6":
            break
        else:
            print("잘못된 선택입니다.")
        
        input("\n계속하려면 Enter를 누르세요...")

if __name__ == "__main__":
    main()








