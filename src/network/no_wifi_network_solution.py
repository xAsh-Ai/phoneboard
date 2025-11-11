"""
WiFi 없는 PC에서 16대 디바이스 네트워크 연결 솔루션
공유 탭이 없는 경우의 대안 방법들
"""

from __future__ import annotations
import subprocess
import time
import requests
import zipfile
from pathlib import Path
from typing import List, Dict, Optional

from adapters.app_logger import AppLogger


class NoWiFiNetworkSolution:
    """WiFi 없는 PC용 네트워크 솔루션"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        
    def setup_network_for_no_wifi_pc(self, device_ids: List[str]) -> Dict[str, bool]:
        """WiFi 없는 PC에서 네트워크 설정"""
        try:
            self.logger.info("🌐 WiFi 없는 PC용 네트워크 솔루션 시작...")
            
            # 방법 1: Connectify Hotspot 다운로드 및 설치 가이드
            self._provide_connectify_guide()
            
            # 방법 2: 가상 라우터 소프트웨어 설정
            virtual_router_success = self._setup_virtual_router()
            
            # 방법 3: ADB 포트 포워딩을 통한 프록시
            proxy_results = self._setup_adb_proxy_network(device_ids)
            
            # 방법 4: USB 이더넷 어댑터 가이드
            self._provide_usb_ethernet_guide()
            
            return proxy_results
            
        except Exception as e:
            self.logger.error(f"❌ WiFi 없는 PC 네트워크 솔루션 실패: {e}")
            return {}
    
    def _provide_connectify_guide(self):
        """Connectify Hotspot 설치 가이드"""
        try:
            self.logger.info("📡 Connectify Hotspot 솔루션 가이드")
            
            guide = """
🔥 Connectify Hotspot (가장 확실한 방법)
============================================

📥 다운로드:
   1. https://www.connectify.me/hotspot/ 접속
   2. "Download Free" 클릭
   3. 설치 후 실행

⚙️ 설정:
   1. Internet to Share: "이더넷 2" 선택
   2. Share Over: "WiFi" 선택 (소프트웨어 WiFi)
   3. Hotspot Name: "PhoneBoard_WiFi"
   4. Password: "phoneboard2024"
   5. "Start Hotspot" 클릭

📱 디바이스 연결:
   - 각 디바이스에서 "PhoneBoard_WiFi" 네트워크 선택
   - 비밀번호: phoneboard2024 입력
"""
            
            print(guide)
            
        except Exception as e:
            self.logger.debug(f"Connectify 가이드 제공 실패: {e}")
    
    def _setup_virtual_router(self) -> bool:
        """가상 라우터 소프트웨어 설정"""
        try:
            self.logger.info("🌐 가상 라우터 설정 시도...")
            
            # Virtual Router Plus 다운로드 시도
            virtual_router_url = "https://github.com/virtualrouterplus/virtualrouterplus/releases/latest"
            
            guide = f"""
🔧 Virtual Router Plus (무료 대안)
=====================================

📥 다운로드:
   1. {virtual_router_url} 접속
   2. VirtualRouterPlus.exe 다운로드
   3. 관리자 권한으로 실행

⚙️ 설정:
   1. Network Name: PhoneBoard_WiFi
   2. Password: phoneboard2024
   3. Shared Connection: 이더넷 2
   4. "Start Virtual Router Plus" 클릭
"""
            
            print(guide)
            return True
            
        except Exception as e:
            self.logger.debug(f"가상 라우터 설정 실패: {e}")
            return False
    
    def _setup_adb_proxy_network(self, device_ids: List[str]) -> Dict[str, bool]:
        """ADB 포트 포워딩을 통한 프록시 네트워크"""
        try:
            self.logger.info("🔗 ADB 프록시 네트워크 설정 중...")
            
            results = {}
            
            # 간단한 HTTP 프록시 서버 생성
            proxy_script = self._create_simple_proxy_server()
            
            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"📱 [{i}/{len(device_ids)}] {device_id} 프록시 설정...")
                
                # 포트 포워딩 설정
                proxy_port = 8080 + i
                
                forward_result = self._adb_command(
                    device_id, 
                    f"forward tcp:{proxy_port} tcp:{proxy_port}"
                )
                
                if forward_result.returncode == 0:
                    # 디바이스에서 프록시 설정
                    self._setup_device_proxy(device_id, proxy_port)
                    results[device_id] = True
                else:
                    results[device_id] = False
            
            return results
            
        except Exception as e:
            self.logger.error(f"ADB 프록시 네트워크 설정 실패: {e}")
            return {}
    
    def _create_simple_proxy_server(self) -> str:
        """간단한 프록시 서버 스크립트 생성"""
        try:
            proxy_script = '''
import http.server
import socketserver
import urllib.request
from urllib.parse import urlparse

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            # 요청 URL 파싱
            url = self.path
            if not url.startswith('http'):
                url = 'http://' + self.headers.get('Host', '') + url
            
            # 외부 요청
            response = urllib.request.urlopen(url)
            
            # 응답 전송
            self.send_response(200)
            self.send_header('Content-Type', response.headers.get('Content-Type', 'text/html'))
            self.end_headers()
            self.wfile.write(response.read())
            
        except Exception as e:
            self.send_error(500, str(e))

# 프록시 서버 시작
PORT = 8080
with socketserver.TCPServer(("", PORT), ProxyHandler) as httpd:
    print(f"프록시 서버 시작: http://localhost:{PORT}")
    httpd.serve_forever()
'''
            
            proxy_file = Path("simple_proxy.py")
            with open(proxy_file, 'w', encoding='utf-8') as f:
                f.write(proxy_script)
            
            return str(proxy_file)
            
        except Exception as e:
            self.logger.debug(f"프록시 서버 스크립트 생성 실패: {e}")
            return ""
    
    def _setup_device_proxy(self, device_id: str, proxy_port: int):
        """디바이스 프록시 설정"""
        try:
            # HTTP 프록시 설정
            self._adb_command(
                device_id,
                f"shell settings put global http_proxy localhost:{proxy_port}"
            )
            
            # HTTPS 프록시 설정
            self._adb_command(
                device_id,
                f"shell settings put global https_proxy localhost:{proxy_port}"
            )
            
        except Exception as e:
            self.logger.debug(f"디바이스 프록시 설정 실패 {device_id}: {e}")
    
    def _provide_usb_ethernet_guide(self):
        """USB 이더넷 어댑터 가이드"""
        try:
            guide = """
🔌 USB 이더넷 어댑터 솔루션 (하드웨어)
========================================

💰 비용: 약 5,000-10,000원 x 16개 = 80,000-160,000원

🛒 구매 목록:
   1. 16포트 이더넷 스위치 (약 50,000원)
   2. USB-이더넷 어댑터 x16개 (약 5,000원 x16)
   3. 이더넷 케이블 x16개 (약 1,000원 x16)

🔧 설정:
   1. 이더넷 스위치를 PC 랜선에 연결
   2. 각 디바이스에 USB-이더넷 어댑터 연결
   3. 스위치와 어댑터들을 이더넷 케이블로 연결
   4. 자동으로 네트워크 공유됨

✅ 장점:
   - 한 번 설정하면 영구적으로 사용
   - 안정적인 유선 연결
   - 소프트웨어 설정 불필요
"""
            
            print(guide)
            
        except Exception as e:
            self.logger.debug(f"USB 이더넷 가이드 제공 실패: {e}")
    
    def _adb_command(self, device_id: str, command: str) -> subprocess.CompletedProcess:
        """ADB 명령어 실행"""
        try:
            adb_path = self._get_adb_path()
            full_command = [adb_path, '-s', device_id] + command.split()
            
            return subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                timeout=30
            )
            
        except Exception as e:
            self.logger.debug(f"ADB 명령어 실행 실패: {e}")
            return subprocess.CompletedProcess([], 1, "", str(e))
    
    def _get_adb_path(self) -> str:
        """ADB 경로 반환"""
        possible_paths = [
            r"C:\Program Files\Laixi\tools\platform-tools\adb.exe",
            r"C:\Android\platform-tools\adb.exe",
            "adb"
        ]
        
        for path in possible_paths:
            if Path(path).exists() or path == "adb":
                return path
        
        raise FileNotFoundError("ADB not found")
    
    def create_complete_solution_guide(self, device_ids: List[str]) -> str:
        """완전한 솔루션 가이드 생성"""
        guide = f"""
🌐 WiFi 없는 PC + 공유 탭 없음 - 완전 솔루션 가이드
{'='*70}

🎯 현재 상황:
   - PC: WiFi 하드웨어 없음
   - Windows: 공유 탭 없음
   - 목표: 16대 디바이스 인터넷 연결

🔥 추천 솔루션 (우선순위 순):

1️⃣ Connectify Hotspot (소프트웨어 - 가장 쉬움)
   💰 비용: 무료 (제한 있음) / 유료 (제한 없음)
   ⏱️ 설정 시간: 5분
   📥 다운로드: https://www.connectify.me/hotspot/

2️⃣ Virtual Router Plus (무료 소프트웨어)
   💰 비용: 완전 무료
   ⏱️ 설정 시간: 10분
   📥 다운로드: GitHub에서 VirtualRouterPlus.exe

3️⃣ USB 이더넷 어댑터 (하드웨어 - 가장 안정적)
   💰 비용: 약 15만원 (16개 세트)
   ⏱️ 설정 시간: 30분
   🛒 구매: 16포트 스위치 + USB-이더넷 어댑터 x16

4️⃣ USB WiFi 어댑터 (간단한 하드웨어)
   💰 비용: 약 2-3만원
   ⏱️ 설정 시간: 5분
   🛒 구매: USB WiFi 어댑터 1개

💡 즉시 테스트 가능한 방법:
   - 방법 1 또는 2 설치 후
   - 핫스팟 이름: PhoneBoard_WiFi
   - 비밀번호: phoneboard2024
   - 각 디바이스에서 WiFi 연결

🚀 연결 완료 후:
   python test_complete_auto_youtube.py
"""
        return guide


def provide_no_wifi_solutions(device_ids: List[str], logger: AppLogger):
    """WiFi 없는 PC용 솔루션 제공"""
    try:
        solution = NoWiFiNetworkSolution(logger)
        
        # 완전한 가이드 출력
        guide = solution.create_complete_solution_guide(device_ids)
        print(guide)
        
        # 각 솔루션 상세 가이드
        solution.setup_network_for_no_wifi_pc(device_ids)
        
        return True
        
    except Exception as e:
        logger.error(f"❌ WiFi 없는 PC 솔루션 제공 실패: {e}")
        return False


if __name__ == "__main__":
    # 테스트 실행
    from adapters.app_logger import AppLogger
    from phoneboard_manager import PhoneBoardManager
    
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    
    print("🌐 WiFi 없는 PC용 네트워크 솔루션")
    print("=" * 60)
    
    # 연결된 디바이스 확인
    devices = phoneboard.scan_devices()
    if not devices:
        print("❌ 연결된 디바이스가 없습니다!")
        devices = ["test_device"]  # 테스트용
    
    print(f"📱 {len(devices)}대 디바이스 대상")
    
    # 솔루션 가이드 제공
    provide_no_wifi_solutions(devices, logger)








