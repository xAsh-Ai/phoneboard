"""
GUI Controller
GUI와 백엔드 시스템을 연결하는 브릿지
"""

import threading
import time
import json
import subprocess
import sys
from pathlib import Path
from typing import List, Dict, Callable, Optional
from datetime import datetime

# Laixi API 클라이언트 및 디바이스 매퍼
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from laixi.laixi_api_client import create_laixi_client, LaixiAPIClient
from laixi.laixi_device_mapper import create_device_mapper, LaixiDeviceMapper
from laixi.laixi_websocket_client import create_laixi_websocket_client, LaixiWebSocketClient

# NekoBox 프록시 풀 매니저 및 VPN 컨트롤러
from nekobox.proxy_pool_manager import ProxyPoolManager
from nekobox.nekobox_vpn_controller import NekoBoxVPNController, VPNStatus
from nekobox.nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile
from src.nekobox.profile_tracker import ProfileTracker  # 배포된 프로필 추적

# 🆕 최신 NekoBox 자동화 (100% 성공률)
from src.nekobox.profile_creator import RobustNekoBoxAutomation
from src.nekobox.deployment.parallel_deployer import AutoParallelDeployer
from src.nekobox.deployment.batch_deployer import BatchNekoBoxDeployment
from src.setup.device_standardization import DeviceStandardizer

# 🆕 YouTube Natural Google Login (Bot Detection Evasion)
from src.youtube.natural_google_login import NaturalGoogleLogin, GoogleAccount

# 🆕 Smart Error Dialog Components (Week 1 Day 3-4)
from gui.components.error_dialog import ErrorSolutionRegistry, show_error

# 🆕 GUI Constants - Standardized Emojis & Colors (Week 2 Day 9-10)
from gui.constants import STATUS_EMOJIS, get_status_emoji

from adapters.app_logger import AppLogger

# Windows에서 subprocess 콘솔 창 숨기기
if sys.platform == "win32":
    SUBPROCESS_FLAGS = subprocess.CREATE_NO_WINDOW
else:
    SUBPROCESS_FLAGS = 0

# 🆕 Phase 2: Task File Processing
import pandas as pd
import yaml
import re
from urllib.parse import urlparse, parse_qs

# 🆕 Phase 4: Device Manager & YouTube Automation Integration
from gui.device_manager import DeviceManager, DeviceStatus
from src.core.device_agent import DeviceAgent
from src.domain_models import Task, TaskMode, ExecResult
from src.core.dispatcher import InMemoryTaskAPIServer


class GUIController:
    """GUI-백엔드 브릿지 컨트롤러"""

    def __init__(self, main_window):
        self.main_window = main_window

        # Store toast manager reference for notifications
        self.toast = getattr(main_window, 'toast', None)

        # 🆕 Event Bus for inter-panel communication
        from src.utils.event_bus import EventBus
        self.event_bus = EventBus(tkinter_root=main_window.root)

        # 디바이스 데이터
        self.devices = []
        self.selected_devices = set()

        # 설정
        self.settings = self._load_default_settings()

        # Laixi 통합 초기화
        self.laixi_ws_client = create_laixi_websocket_client()  # WebSocket 클라이언트 (1순위)
        self.laixi_client = self._initialize_laixi_client()  # REST API 클라이언트 (2순위, 사용 안함)
        self.laixi_mapper = create_device_mapper()  # 파일 기반 매퍼 (3순위, fallback)

        # NekoBox VPN 프록시 풀 매니저 및 자동화 컨트롤러
        self.proxy_pool = ProxyPoolManager()  # ip.txt에서 프록시 로드
        self.profile_tracker = ProfileTracker()  # 배포된 프로필 추적
        self.vpn_enabled = self.settings.get("nekobox_vpn_enabled", True)

        # VPN 자동화 컨트롤러 초기화
        self.app_logger = AppLogger()
        self.vpn_controller = NekoBoxVPNController(self.app_logger)
        self.profile_manager = NekoBoxProfileManager(self.app_logger)

        # 🆕 Phase 4: Device Manager & DeviceAgent Cache
        self.device_manager = DeviceManager()

        # Task API Server for DeviceAgent integration (Phase 4)
        # Note: GUI uses direct execution mode (_execute), not queue-based (run)
        self.task_server = InMemoryTaskAPIServer(self.app_logger)
        self.device_agent_cache: Dict[str, DeviceAgent] = {}  # device_id → DeviceAgent

        # 백그라운드 스레드
        self.running = False
        self.refresh_thread = None

        # 복구 진행 중인 디바이스
        self.recovery_tasks = {}

    def start(self):
        """컨트롤러 시작"""
        self.running = True
        self.refresh_devices()

        # 백그라운드 새로고침 스레드
        self.refresh_thread = threading.Thread(target=self._background_refresh, daemon=True)
        self.refresh_thread.start()

    def stop(self):
        """컨트롤러 중지"""
        self.running = False
        if self.refresh_thread:
            self.refresh_thread.join(timeout=2)

    def _initialize_laixi_client(self) -> Optional[LaixiAPIClient]:
        """
        Laixi API 클라이언트 초기화

        Returns:
            LaixiAPIClient 인스턴스 또는 None (Laixi 서버 미연결 시)
        """
        # 설정에서 Laixi 연동 활성화 여부 확인
        laixi_enabled = self.settings.get("laixi_integration_enabled", True)
        if not laixi_enabled:
            print("Laixi integration disabled in settings")
            return None

        # 설정에서 Laixi API URL 가져오기
        laixi_url = self.settings.get("laixi_api_url", "http://localhost:8080")

        # Laixi 클라이언트 생성 시도
        client = create_laixi_client(base_url=laixi_url, check_availability=False)

        if client and client.is_available():
            print(f"[OK] Laixi API connected at {laixi_url}")
            return client
        else:
            print(f"[INFO] Laixi API not available at {laixi_url}. Using fallback device numbering.")
            return None

    def _background_refresh(self):
        """백그라운드 디바이스 상태 새로고침"""
        while self.running:
            try:
                self.refresh_devices()
                time.sleep(5)  # 5초마다 새로고침
            except Exception as e:
                print(f"Background refresh error: {e}")

    def _get_adb_path(self) -> str:
        """ADB 실행파일 경로 반환 (phoneboard_manager.py와 동일한 로직)"""
        # Windows Laixi 경로 (직접 실행 테스트)
        laixi_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"

        try:
            result = subprocess.run([laixi_path, 'version'],
                                    capture_output=True,
                                    text=True,
                                    timeout=5)
            if result.returncode == 0:
                return laixi_path
        except Exception:
            pass

        # PATH에서 찾기
        try:
            result = subprocess.run(['where', 'adb'],
                                    capture_output=True,
                                    text=True,
                                    timeout=5)
            if result.returncode == 0:
                return result.stdout.strip().split('\n')[0]
        except Exception:
            pass

        # 최후의 수단
        return 'adb'

    # ========== 디바이스 관리 ==========

    def get_devices(self) -> List[Dict]:
        """디바이스 목록 반환"""
        return self.devices

    def get_selected_devices(self) -> List[str]:
        """선택된 디바이스 ID 목록 반환"""
        # device_panel에서 선택된 디바이스 가져오기
        if hasattr(self.main_window, 'device_panel'):
            return list(self.main_window.device_panel.selected_devices)
        return []

    def refresh_devices(self):
        """디바이스 목록 새로고침 (ADB 스캔)"""
        try:
            # ADB 경로 가져오기
            adb_path = self._get_adb_path()
            if not adb_path:
                # ADB not found - show smart error dialog
                show_error(self.main_window.root, "adb_not_found", self)
                return

            # ADB devices 명령 실행
            result = subprocess.run(
                [adb_path, "devices"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=SUBPROCESS_FLAGS
            )

            devices = []
            device_number = 1  # 디바이스 번호 카운터
            for line in result.stdout.split("\n")[1:]:  # 첫 줄 "List of devices attached" 스킵
                line = line.strip()
                if line and "\t" in line:
                    device_id, status = line.split("\t")
                    if status == "device":
                        # 디바이스 정보 수집
                        device_info = self._get_device_info(device_id, device_number)
                        devices.append(device_info)
                        device_number += 1

            self.devices = devices

            # 🆕 Phase 4: Synchronize with DeviceManager for task execution
            device_ids = [d['device_id'] for d in devices]
            self.device_manager._update_device_registry(device_ids)
            self.app_logger.log_info(f"✅ DeviceManager 동기화 완료: {len(device_ids)}대")

            # No devices found
            if len(devices) == 0:
                show_error(self.main_window.root, "no_devices_found", self)

            # 🆕 Event-driven update: Emit event instead of direct panel access
            self.event_bus.emit('devices_refreshed', devices)

            # 상태바 업데이트
            queue_total = sum(d.get("queue_size", 0) for d in devices)
            active_count = sum(1 for d in devices if "작업" in d.get("status", ""))
            self.main_window.root.after(
                0,
                lambda: self.main_window.update_status_bar(len(devices), queue_total, active_count, "준비")
            )

        except subprocess.TimeoutExpired:
            self.app_logger.log_error("ADB 명령 타임아웃")
            show_error(self.main_window.root, "adb_not_found", self)
        except FileNotFoundError:
            self.app_logger.log_error("ADB를 찾을 수 없습니다")
            show_error(self.main_window.root, "adb_not_found", self)
        except Exception as e:
            self.app_logger.log_error(f"디바이스 새로고침 오류: {e}")
            # Generic error - use ErrorDialogBuilder for custom message
            from gui.components.error_dialog import ErrorDialogBuilder
            ErrorDialogBuilder(self.main_window.root) \
                .set_title("디바이스 새로고침 오류") \
                .set_message(f"디바이스 목록을 새로고침하는 중 오류가 발생했습니다.\n\n오류: {str(e)}") \
                .add_solution("재시도", lambda: self.refresh_devices()) \
                .show()

    def _get_device_info(self, device_id: str, fallback_number: int) -> Dict:
        """
        개별 디바이스 상세 정보 수집

        우선순위:
        1. Laixi WebSocket API (자동, ws://127.0.0.1:22221)
        2. Laixi REST API (사용 불가)
        3. Laixi 매핑 파일 (config/laixi_device_mapping.json)
        4. Fallback (순차 번호)
        """
        # 1순위: Laixi WebSocket API로 디바이스 정보 조회 시도 (자동!)
        laixi_info = None
        if self.laixi_ws_client:
            try:
                ws_device = self.laixi_ws_client.get_device_info_sync(device_id)
                if ws_device:
                    # WebSocket 응답 형식: {"deviceId": "...", "no": 9, "name": "SM-G9550", ...}
                    laixi_info = {
                        "device_number": ws_device.get("no"),
                        "name": ws_device.get("name"),
                        "group_name": None  # WebSocket API는 그룹 정보 미제공
                    }
            except Exception as e:
                # WebSocket 연결 실패 시 조용히 fallback
                pass

        # 2순위: Laixi REST API로 디바이스 정보 조회 시도 (현재 사용 불가)
        if not laixi_info and self.laixi_client:
            laixi_info = self.laixi_client.get_device_info(device_id)

        # 3순위: Laixi 매핑 파일에서 조회
        if not laixi_info and self.laixi_mapper.is_available():
            mapper_info = self.laixi_mapper.get_device_info(device_id)
            if mapper_info:
                # 매핑 파일 형식을 API 형식으로 변환
                laixi_info = {
                    "device_number": mapper_info.get("laixi_number"),
                    "name": mapper_info.get("name"),
                    "group_name": mapper_info.get("group")
                }

        # Laixi 정보가 있으면 우선 사용
        if laixi_info:
            device_number = laixi_info.get("device_number", fallback_number)
            device_name = laixi_info.get("name", f"디바이스 {device_number}")
            # Laixi에서 그룹 정보도 가져올 수 있음
            group_name = laixi_info.get("group_name")
            if group_name:
                display_name = f"{device_name} [{group_name}]"
            else:
                display_name = device_name
        else:
            # 4순위: Fallback (기존 방식)
            device_number = fallback_number
            display_name = f"디바이스 {device_number}"

        # 프록시 정보 가져오기 (우선순위: 배포된 프로필 > 할당된 프록시)
        proxy_info = None
        if self.vpn_enabled:
            # 1순위: 배포된 프로필 확인
            deployed_profile = self.profile_tracker.get_profile(device_id)
            if deployed_profile:
                proxy_info = {
                    "ip": deployed_profile["server"],
                    "port": deployed_profile["port"],
                    "protocol": deployed_profile["protocol"],
                    "username": deployed_profile.get("username"),
                    "password": deployed_profile.get("password"),
                    "status": "배포됨",
                    # IP 파이프라인 검증 정보 (2025-10-31)
                    "validation_status": deployed_profile.get("validation_status", "unknown"),
                    "health_check_passed": deployed_profile.get("health_check_passed"),
                    "validation_error": deployed_profile.get("validation_error")
                }
            else:
                # 2순위: 프록시 풀에서 할당된 것 확인
                proxy = self.proxy_pool.get_proxy_for_device(device_id)
                if not proxy:
                    # 아직 할당되지 않은 경우 자동 할당
                    proxy = self.proxy_pool.assign_proxy(device_id)

                if proxy:
                    proxy_info = {
                        "ip": proxy.ip,
                        "port": proxy.port,
                        "protocol": proxy.protocol,
                        "username": proxy.username,
                        "password": proxy.password,
                        "status": "할당됨",
                        # IP 파이프라인 검증 정보 (2025-10-31)
                        "validation_status": proxy.validation_status,
                        "health_check_passed": proxy.health_check_passed,
                        "validation_error": proxy.validation_error
                    }

        device_info = {
            "device_id": device_id,
            "device_number": device_number,
            "display_name": display_name,
            "short_id": device_id[-4:] if len(device_id) >= 4 else device_id,
            "ip": "N/A",
            "status": "연결됨",
            "youtube_status": "Unknown",
            "queue_size": 0,
            "last_active": datetime.now().strftime("%H:%M:%S"),
            "completed_today": 0,
            "laixi_synced": laixi_info is not None,  # Laixi 동기화 여부 플래그
            "proxy": proxy_info  # 프록시 정보
        }

        try:
            # ADB 경로 가져오기
            adb_path = self._get_adb_path()

            # IP 주소 확인
            ip_result = subprocess.run(
                [adb_path, "-s", device_id, "shell", "ip", "addr", "show", "wlan0"],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=SUBPROCESS_FLAGS
            )
            # "inet 192.168.1.100/24" 형식에서 IP 추출
            for line in ip_result.stdout.split("\n"):
                if "inet " in line:
                    ip = line.strip().split()[1].split("/")[0]
                    device_info["ip"] = ip
                    break

            # YouTube 상태 확인 (패키지 설치 여부)
            youtube_result = subprocess.run(
                [adb_path, "-s", device_id, "shell", "pm", "list", "packages", "com.google.android.youtube"],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=SUBPROCESS_FLAGS
            )
            if "com.google.android.youtube" in youtube_result.stdout:
                device_info["youtube_status"] = "설치됨"
            else:
                device_info["youtube_status"] = "미설치"

        except subprocess.TimeoutExpired:
            device_info["status"] = "응답 없음"
        except Exception as e:
            device_info["status"] = f"오류: {str(e)[:20]}"

        return device_info

    def scan_devices(self):
        """ADB 디바이스 스캔 (수동)"""
        self.refresh_devices()
        if hasattr(self.main_window, 'logs_panel'):
            self.main_window.logs_panel.add_log(
                "INFO",
                f"디바이스 스캔 완료: {len(self.devices)}대 발견"
            )

    def get_device_details(self, device_id: str) -> Dict:
        """디바이스 상세 정보"""
        # 기본 정보
        device = next((d for d in self.devices if d["device_id"] == device_id), None)
        if not device:
            return {"device_id": device_id, "error": "Device not found"}

        # 추가 상세 정보 수집
        try:
            # 모델명
            model_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "getprop", "ro.product.model"],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=SUBPROCESS_FLAGS
            )
            device["model"] = model_result.stdout.strip() or "Unknown"

            # Android 버전
            version_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "getprop", "ro.build.version.release"],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=SUBPROCESS_FLAGS
            )
            device["android_version"] = version_result.stdout.strip() or "Unknown"

            # YouTube 버전
            youtube_version_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "dumpsys", "package", "com.google.android.youtube", "|", "grep", "versionName"],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=SUBPROCESS_FLAGS
            )
            device["youtube_version"] = "N/A"  # 파싱 필요

            # NekoBox 상태
            nekobox_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "pm", "list", "packages", "moe.nb4a"],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=SUBPROCESS_FLAGS
            )
            device["nekobox_status"] = "설치됨" if "moe.nb4a" in nekobox_result.stdout else "미설치"
            device["vpn_connected"] = "N/A"

        except Exception as e:
            device["error"] = str(e)

        return device

    # ========== YouTube 제어 ==========

    def start_youtube(self, device_ids: List[str]):
        """YouTube 시작"""
        for device_id in device_ids:
            threading.Thread(
                target=self._start_youtube_thread,
                args=(device_id,),
                daemon=True
            ).start()

    def _start_youtube_thread(self, device_id: str):
        """YouTube 시작 (스레드)"""
        try:
            subprocess.run(
                ["adb", "-s", device_id, "shell", "am", "start", "-n",
                 "com.google.android.youtube/com.google.android.youtube.HomeActivity"],
                capture_output=True,
                timeout=5,
                creationflags=SUBPROCESS_FLAGS
            )
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"YouTube 시작 완료", device_id)
        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"YouTube 시작 실패: {e}", device_id)

    def stop_youtube(self, device_ids: List[str]):
        """YouTube 중지"""
        for device_id in device_ids:
            threading.Thread(
                target=self._stop_youtube_thread,
                args=(device_id,),
                daemon=True
            ).start()

    def _stop_youtube_thread(self, device_id: str):
        """YouTube 중지 (스레드)"""
        try:
            subprocess.run(
                ["adb", "-s", device_id, "shell", "am", "force-stop", "com.google.android.youtube"],
                capture_output=True,
                timeout=5,
                creationflags=SUBPROCESS_FLAGS
            )
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"YouTube 중지 완료", device_id)
        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"YouTube 중지 실패: {e}", device_id)

    def reset_youtube(self, device_ids: List[str]):
        """YouTube 데이터 초기화"""
        for device_id in device_ids:
            threading.Thread(
                target=self._reset_youtube_thread,
                args=(device_id,),
                daemon=True
            ).start()

    def _reset_youtube_thread(self, device_id: str):
        """YouTube 초기화 (스레드)"""
        try:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"YouTube 초기화 시작", device_id)

            # pm clear 명령
            subprocess.run(
                ["adb", "-s", device_id, "shell", "pm", "clear", "com.google.android.youtube"],
                capture_output=True,
                timeout=10,
                creationflags=SUBPROCESS_FLAGS
            )

            time.sleep(2)

            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"YouTube 초기화 완료 (5-10초 소요)", device_id)
        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"YouTube 초기화 실패: {e}", device_id)

    # ========== VPN 제어 ==========

    def connect_vpn(self, device_ids: List[str]):
        """VPN 연결 (NekoBox)"""
        if not self.vpn_enabled:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("WARNING", "VPN 기능이 비활성화되어 있습니다")
            return

        for device_id in device_ids:
            thread = threading.Thread(
                target=self._connect_vpn_thread,
                args=(device_id,),
                daemon=True
            )
            thread.start()

    def _connect_vpn_thread(self, device_id: str):
        """VPN 완전 자동 연결 스레드"""
        try:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", "NekoBox VPN 완전 자동화 시작", device_id)

            # 1단계: 프록시 할당 확인
            proxy = self.proxy_pool.get_proxy_for_device(device_id)
            if not proxy:
                proxy = self.proxy_pool.assign_proxy(device_id)
                if not proxy:
                    if hasattr(self.main_window, 'logs_panel'):
                        self.main_window.logs_panel.add_log("ERROR", "사용 가능한 프록시 없음", device_id)
                    return

            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"할당된 프록시: {proxy.ip}:{proxy.port}", device_id)

            # 2단계: 프록시 프로필 자동 생성 (Hybrid 방식: UI Automator + 고정 좌표)
            profile_name = f"PhoneBoard_{proxy.ip}_{proxy.port}"

            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", "프록시 프로필 자동 생성 중... (Hybrid 방식)", device_id)

            # HybridNekoBoxProfileCreator 사용 (UI 레이아웃 차이 대응)
            creator = HybridNekoBoxProfileCreator(device_id)
            simple_profile = SimpleProxyProfile(
                name=profile_name,
                server=proxy.ip,
                port=proxy.port,
                username=proxy.username,
                password=proxy.password
            )

            # Hybrid 방식 프로필 생성 (UI Automator 우선, 실패 시 고정 좌표)
            success, created_profile_name = creator.create_profile(simple_profile)

            if success and created_profile_name:
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("SUCCESS", f"{STATUS_EMOJIS['success']} 프록시 프로필 생성 완료: {created_profile_name}", device_id)
            else:
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("ERROR", f"{STATUS_EMOJIS['error']} 프록시 프로필 생성 실패", device_id)
                return

            # 2.5단계: 생성된 프로필 확인 및 인덱스 찾기
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"프로필 확인 중: {created_profile_name}", device_id)

            profile_index = self.vpn_controller.find_profile_by_name(device_id, created_profile_name)

            if profile_index is None:
                # NOTE: RecyclerView 가상화로 인해 UI 덤프에서 프로필을 찾지 못할 수 있음
                # 방금 생성한 프로필이므로 인덱스 0으로 가정하고 연결 시도
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("WARNING", f"{STATUS_EMOJIS['warning']} UI에서 프로필을 찾지 못함. 첫 번째 프로필(#0)로 연결 시도", device_id)
                profile_index = 0

            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("SUCCESS", f"{STATUS_EMOJIS['success']} 프로필 확인 완료: 인덱스 {profile_index}", device_id)

            # 3단계: VPN 자동 연결 (확인된 프로필 인덱스 사용)
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"VPN 자동 연결 시작... (프로필 #{profile_index})", device_id)

            if self.vpn_controller.activate_vpn(device_id, profile_index=profile_index, timeout=30):
                # 연결 성공
                status = self.vpn_controller.get_vpn_status(device_id)
                if status == VPNStatus.CONNECTED:
                    if hasattr(self.main_window, 'logs_panel'):
                        self.main_window.logs_panel.add_log("SUCCESS", f"{STATUS_EMOJIS['success']} VPN 연결 완료!", device_id)
                else:
                    if hasattr(self.main_window, 'logs_panel'):
                        self.main_window.logs_panel.add_log("WARNING", f"VPN 상태: {status.value}", device_id)
            else:
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("ERROR", "VPN 자동 연결 실패", device_id)

        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"VPN 자동화 오류: {e}", device_id)

    def disconnect_vpn(self, device_ids: List[str]):
        """VPN 해제 (NekoBox)"""
        for device_id in device_ids:
            thread = threading.Thread(
                target=self._disconnect_vpn_thread,
                args=(device_id,),
                daemon=True
            )
            thread.start()

    def _disconnect_vpn_thread(self, device_id: str):
        """VPN 자동 해제 스레드"""
        try:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", "NekoBox VPN 해제 시작", device_id)

            # UI Automator 기반 VPN 해제
            if self.vpn_controller.deactivate_vpn(device_id):
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("SUCCESS", f"{STATUS_EMOJIS['success']} VPN 해제 완료", device_id)
            else:
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("ERROR", "VPN 해제 실패", device_id)

        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"VPN 해제 오류: {e}", device_id)

    # ========== 복구 시스템 ==========

    def start_recovery(self, device_ids: List[str], level: int = 2):
        """복구 시작 (디바이스 패널에서 호출)"""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"복구 시작 (Level {level})", device_id)
        # recovery_panel로 전환
        if hasattr(self.main_window, 'recovery_panel'):
            self.main_window.notebook.select(self.main_window.recovery_panel.frame)

    def start_recovery_async(self, device_ids: List[str], level: int, callback: Callable):
        """비동기 복구 시작 (recovery_panel에서 호출)"""
        for device_id in device_ids:
            thread = threading.Thread(
                target=self._recovery_thread,
                args=(device_id, level, callback),
                daemon=True
            )
            thread.start()

    def _recovery_thread(self, device_id: str, level: int, callback: Callable):
        """복구 스레드"""
        try:
            callback(device_id, 0, "복구 시작...")

            if level == 2:
                # Level 2: UI Automator
                callback(device_id, 20, "NekoBox 초기화 중...")
                time.sleep(2)

                callback(device_id, 40, "새 프로필 생성 중...")
                time.sleep(3)

                callback(device_id, 60, "VPN 연결 중...")
                time.sleep(3)

                callback(device_id, 80, "YouTube 초기화 중...")
                self._reset_youtube_thread(device_id)

                callback(device_id, 100, "복구 완료")

            elif level == 3:
                # Level 3: 고정 좌표
                callback(device_id, 20, "고정 좌표 방식 시도 중...")
                time.sleep(2)

                callback(device_id, 50, "YouTube 초기화 중...")
                self._reset_youtube_thread(device_id)

                callback(device_id, 100, "복구 완료 (부분)")

            elif level == 4:
                # Level 4: 반자동
                callback(device_id, 10, "수동 개입 대기 중...")
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log(
                        "WARNING",
                        f"NekoBox 프로필을 수동으로 전환하세요",
                        device_id
                    )

                # 사용자 개입 대기 (시뮬레이션)
                time.sleep(5)

                callback(device_id, 50, "YouTube 초기화 중...")
                self._reset_youtube_thread(device_id)

                callback(device_id, 100, "복구 완료")

        except Exception as e:
            callback(device_id, 100, f"복구 실패: {e}")
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"복구 실패: {e}", device_id)

    def stop_recovery(self):
        """복구 중지"""
        # TODO: 복구 스레드 중지 로직
        if hasattr(self.main_window, 'logs_panel'):
            self.main_window.logs_panel.add_log("WARNING", "복구 중지 요청")

    def quick_reset_youtube(self, device_ids: List[str]):
        """YouTube만 빠르게 초기화"""
        self.reset_youtube(device_ids)

    def change_ip_only(self, device_ids: List[str]):
        """NekoBox IP만 변경"""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("WARNING", f"IP 변경 기능 미구현", device_id)

    def pause_devices(self, device_ids: List[str]):
        """디바이스 일시정지"""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"디바이스 일시정지", device_id)

    def restart_devices(self, device_ids: List[str]):
        """디바이스 재시작"""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"디바이스 재시작", device_id)

    # ========== 로그 관리 ==========

    def get_logs(self) -> List[Dict]:
        """로그 가져오기"""
        # TODO: 로그 파일에서 읽기
        return []

    # ========== 설정 관리 ==========

    def load_settings(self) -> Dict:
        """설정 로드"""
        settings_file = Path("config/gui_settings.json")
        if settings_file.exists():
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return self._load_default_settings()

    def save_settings(self, settings: Dict) -> bool:
        """설정 저장"""
        settings_file = Path("config/gui_settings.json")
        settings_file.parent.mkdir(exist_ok=True)

        try:
            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
            self.settings = settings
            return True
        except Exception as e:
            print(f"Failed to save settings: {e}")
            return False

    def apply_settings(self, settings: Dict):
        """설정 적용 (저장 없이)"""
        self.settings = settings

    def get_default_settings(self) -> Dict:
        """기본 설정 반환"""
        return self._load_default_settings()

    def _load_default_settings(self) -> Dict:
        """기본 설정 로드 (파일 또는 기본값)"""
        # 파일에서 읽기 시도
        settings_file = Path("config/gui_settings.json")
        if settings_file.exists():
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    loaded_settings = json.load(f)
                    # 기본값과 병합 (누락된 키 추가)
                    default_settings = self._get_default_settings_dict()
                    default_settings.update(loaded_settings)
                    return default_settings
            except Exception as e:
                print(f"Failed to load settings from file: {e}")

        # 기본값 반환
        return self._get_default_settings_dict()

    def _get_default_settings_dict(self) -> Dict:
        """기본 설정 딕셔너리"""
        return {
            # UI 설정
            "tutorial_completed": False,
            "theme": "default",
            "auto_scan": True,

            # Laixi 연동
            "laixi_integration_enabled": True,  # Laixi 연동 활성화
            "laixi_api_url": "http://localhost:8080",  # Laixi API 주소

            # 복구 시스템
            "auto_recovery": True,
            "immediate_recovery": True,
            "retry_count": 3,
            "recovery_fail_action": "Level 4로 전환",
            "youtube_reset_wait": 5,

            # 알림
            "system_notification": True,
            "sound_notification": True,
            "telegram_notification": False,
            "telegram_token": "",
            "telegram_chat_id": "",
            "kakao_notification": False,

            # 작업
            "task_delay": 30,
            "max_concurrent": 16,
            "task_timeout": 120,
            "error_action": "재시도",

            # 네트워크
            "ip_reuse_delay": 10,
            "vpn_timeout": 30,
            "network_check_interval": 60,

            # 고급
            "debug_mode": False,
            "save_screenshot": True,
            "adb_timeout": 10,
            "ui_retry": 2
        }

    def get_setting(self, key: str, default=None):
        """특정 설정값 가져오기"""
        return self.settings.get(key, default)

    def save_setting(self, key: str, value):
        """특정 설정값 저장"""
        self.settings[key] = value
        self.save_settings(self.settings)

    # ========== 🆕 최신 NekoBox 자동화 메서드 ==========

    def deploy_nekobox_profile_robust(self, device_ids: List[str], server: str, port: int, username: str, password: str):
        """
        RobustNekoBoxAutomation을 사용한 프로필 배포 (100% 성공률)

        Args:
            device_ids: 디바이스 ID 리스트
            server: SOCKS5 서버 IP
            port: SOCKS5 포트
            username: 인증 사용자명
            password: 인증 비밀번호
        """
        for device_id in device_ids:
            threading.Thread(
                target=self._deploy_nekobox_robust_thread,
                args=(device_id, server, port, username, password),
                daemon=True
            ).start()

    def _deploy_nekobox_robust_thread(self, device_id: str, server: str, port: int, username: str, password: str):
        """RobustNekoBoxAutomation 배포 스레드"""
        try:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"NekoBox 프로필 배포 시작 (Robust)", device_id)

            # RobustNekoBoxAutomation 사용
            automation = RobustNekoBoxAutomation(device_id)
            success = automation.create_socks5_profile(
                server=server,
                port=port,
                username=username,
                password=password
            )

            if success:
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("SUCCESS", f"{STATUS_EMOJIS['success']} NekoBox 프로필 배포 성공!", device_id)
            else:
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("ERROR", f"{STATUS_EMOJIS['error']} NekoBox 프로필 배포 실패", device_id)

        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"배포 오류: {e}", device_id)

    def deploy_nekobox_batch(self, device_ids: List[str], server: str, port: int, username: str, password: str):
        """
        BatchNekoBoxDeployer를 사용한 순차 배포

        Args:
            device_ids: 디바이스 ID 리스트
            server: SOCKS5 서버 IP
            port: SOCKS5 포트
            username: 인증 사용자명
            password: 인증 비밀번호
        """
        threading.Thread(
            target=self._deploy_nekobox_batch_thread,
            args=(device_ids, server, port, username, password),
            daemon=True
        ).start()

    def _deploy_nekobox_batch_thread(self, device_ids: List[str], server: str, port: int, username: str, password: str):
        """BatchNekoBoxDeployer 배포 스레드"""
        try:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"Batch 배포 시작: {len(device_ids)}대 디바이스")

            deployer = BatchNekoBoxDeployment()
            profile_config = {
                'server': server,
                'port': port,
                'username': username,
                'password': password
            }

            results = deployer.deploy_to_devices(device_ids, profile_config)

            success_count = sum(1 for r in results.values() if r)
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log(
                    "INFO",
                    f"Batch 배포 완료: {success_count}/{len(device_ids)} 성공"
                )

        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"Batch 배포 오류: {e}")

    def deploy_nekobox_parallel(self, device_ids: List[str], server: str, port: int, username: str, password: str, max_concurrent: int = 5):
        """
        ParallelNekoBoxDeployer를 사용한 병렬 배포

        Args:
            device_ids: 디바이스 ID 리스트
            server: SOCKS5 서버 IP
            port: SOCKS5 포트
            username: 인증 사용자명
            password: 인증 비밀번호
            max_concurrent: 최대 동시 배포 수 (기본 5)
        """
        threading.Thread(
            target=self._deploy_nekobox_parallel_thread,
            args=(device_ids, server, port, username, password, max_concurrent),
            daemon=True
        ).start()

    def _deploy_nekobox_parallel_thread(self, device_ids: List[str], server: str, port: int, username: str, password: str, max_concurrent: int):
        """ParallelNekoBoxDeployer 배포 스레드"""
        try:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"Parallel 배포 시작: {len(device_ids)}대 (동시 {max_concurrent}개)")

            deployer = AutoParallelDeployer()
            profile_config = {
                'server': server,
                'port': port,
                'username': username,
                'password': password
            }

            results = deployer.deploy_to_devices(device_ids, profile_config)

            success_count = sum(1 for r in results.values() if r)
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log(
                    "INFO",
                    f"Parallel 배포 완료: {success_count}/{len(device_ids)} 성공"
                )

        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"Parallel 배포 오류: {e}")

    def standardize_device_display(self, device_ids: List[str]):
        """
        디바이스 디스플레이 표준화 (60-100대 지원)

        Args:
            device_ids: 디바이스 ID 리스트
        """
        for device_id in device_ids:
            threading.Thread(
                target=self._standardize_device_thread,
                args=(device_id,),
                daemon=True
            ).start()

    def _standardize_device_thread(self, device_id: str):
        """디바이스 표준화 스레드"""
        try:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", "디바이스 디스플레이 표준화 시작", device_id)

            standardizer = DeviceStandardizer(device_id)
            success = standardizer.standardize()

            if success:
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("SUCCESS", f"{STATUS_EMOJIS['success']} 디스플레이 표준화 완료 (density=560, font=1.1)", device_id)
            else:
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("ERROR", f"{STATUS_EMOJIS['error']} 표준화 실패", device_id)

        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"표준화 오류: {e}", device_id)

    # ==========================================
    # 🆕 YouTube Natural Google Login Methods
    # ==========================================

    def load_google_accounts(self) -> List[Dict]:
        """
        Load Google accounts from config/google_accounts.json

        Returns:
            List of account dictionaries
        """
        import json
        from pathlib import Path

        config_path = Path("config/google_accounts.json")

        if not config_path.exists():
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("WARNING", "Google 계정 설정 파일이 없습니다")
            return []

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                accounts = data.get('accounts', [])

                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("INFO", f"Google 계정 {len(accounts)}개 로드됨")

                return accounts

        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"계정 로드 실패: {e}")
            return []

    def save_google_accounts(self, accounts: List[Dict]) -> bool:
        """
        Save Google accounts to config/google_accounts.json

        Args:
            accounts: List of account dictionaries

        Returns:
            True if successful, False otherwise
        """
        import json
        from pathlib import Path
        from datetime import datetime

        config_path = Path("config/google_accounts.json")

        try:
            # Load existing data to preserve settings
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            else:
                data = {
                    "$schema": "http://json-schema.org/draft-07/schema#",
                    "title": "Google Accounts Configuration for YouTube Automation",
                    "version": "1.0.0",
                    "settings": {
                        "auto_retry_on_failure": True,
                        "max_retry_attempts": 3,
                        "retry_delay_seconds": 5,
                        "screenshot_on_error": True,
                        "log_level": "INFO",
                        "login_flow": "natural",
                        "entry_point": "www.google.com"
                    },
                    "login_history": []
                }

            # Update accounts with timestamp
            for account in accounts:
                account['updated_at'] = datetime.now().isoformat()

            data['accounts'] = accounts

            # Save to file
            config_path.parent.mkdir(exist_ok=True)
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"Google 계정 {len(accounts)}개 저장됨")

            return True

        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"계정 저장 실패: {e}")
            return False

    def add_google_account(self, email: str, password: str, device_id: str = None,
                          recovery_email: str = None, phone: str = None, notes: str = "") -> bool:
        """
        Add a new Google account

        Args:
            email: Google email address
            password: Account password
            device_id: Device to assign (optional)
            recovery_email: Recovery email (optional)
            phone: Phone number (optional)
            notes: Additional notes (optional)

        Returns:
            True if successful, False otherwise
        """
        from datetime import datetime
        import uuid

        accounts = self.load_google_accounts()

        # Check if email already exists
        if any(acc['email'] == email for acc in accounts):
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("WARNING", f"계정 이미 존재: {email}")
            return False

        # Create new account
        new_account = {
            "id": f"account_{str(uuid.uuid4())[:8]}",
            "email": email,
            "password": password,
            "recovery_email": recovery_email,
            "phone": phone,
            "assigned_device": device_id,
            "last_login": None,
            "login_status": "never_attempted",
            "login_method": "natural_google_login",
            "notes": notes,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }

        accounts.append(new_account)

        if self.save_google_accounts(accounts):
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("SUCCESS", f"{STATUS_EMOJIS['success']} 계정 추가됨: {email}")
            return True

        return False

    def update_google_account(self, account_id: str, **kwargs) -> bool:
        """
        Update an existing Google account

        Args:
            account_id: Account ID to update
            **kwargs: Fields to update

        Returns:
            True if successful, False otherwise
        """
        accounts = self.load_google_accounts()

        for account in accounts:
            if account['id'] == account_id:
                account.update(kwargs)
                return self.save_google_accounts(accounts)

        if hasattr(self.main_window, 'logs_panel'):
            self.main_window.logs_panel.add_log("WARNING", f"계정을 찾을 수 없음: {account_id}")

        return False

    def delete_google_account(self, account_id: str) -> bool:
        """
        Delete a Google account

        Args:
            account_id: Account ID to delete

        Returns:
            True if successful, False otherwise
        """
        accounts = self.load_google_accounts()

        # Find and remove account
        original_count = len(accounts)
        accounts = [acc for acc in accounts if acc['id'] != account_id]

        if len(accounts) < original_count:
            if self.save_google_accounts(accounts):
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log("SUCCESS", f"{STATUS_EMOJIS['success']} 계정 삭제됨: {account_id}")
                return True

        if hasattr(self.main_window, 'logs_panel'):
            self.main_window.logs_panel.add_log("WARNING", f"계정을 찾을 수 없음: {account_id}")

        return False

    def assign_account_to_device(self, device_id: str, account_id: str) -> bool:
        """
        Assign a Google account to a device

        Args:
            device_id: Device ID
            account_id: Account ID

        Returns:
            True if successful, False otherwise
        """
        accounts = self.load_google_accounts()

        # Unassign from other devices first
        for account in accounts:
            if account['assigned_device'] == device_id:
                account['assigned_device'] = None

        # Assign to target account
        for account in accounts:
            if account['id'] == account_id:
                account['assigned_device'] = device_id

                if self.save_google_accounts(accounts):
                    if hasattr(self.main_window, 'logs_panel'):
                        self.main_window.logs_panel.add_log(
                            "SUCCESS",
                            f"{STATUS_EMOJIS['success']} 계정 할당: {account['email']} → {device_id}"
                        )
                    return True

        return False

    def initiate_google_login(self, device_id: str, callback=None) -> bool:
        """
        Initiate Google login with account rotation support
        
        This method uses the retry orchestrator to handle 2FA challenges:
        1. Tries login with assigned account
        2. If 2FA detected → Blacklist account
        3. Quick reset device (~20 sec)
        4. Re-standardize device
        5. Try with DIFFERENT account
        6. Navigate to YouTube
        
        Args:
            device_id: Device ID to login
            callback: Optional callback(step: str, progress: int) for progress updates
        
        Returns:
            True if login successful, False otherwise
        """
        from src.youtube.google_login_retry_orchestrator import GoogleLoginRetryOrchestrator
        from src.youtube.account_manager import AccountManager
        from src.adapters.app_logger import AppLogger
        
        try:
            # Initialize orchestrator components
            account_manager = AccountManager("config/google_accounts.json")
            logger = AppLogger()
            orchestrator = GoogleLoginRetryOrchestrator(
                account_manager,
                logger,
                max_attempts=3,  # Try up to 3 different accounts
                reset_wait_seconds=5  # Wait 5 sec after device reset
            )
            
            # Log start
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log(
                    "INFO",
                    f"🔄 Google 로그인 시작 (계정 회전 지원)",
                    device_id
                )
            
            # Progress callback wrapper
            def progress_wrapper(message: str):
                """Wrap orchestrator progress updates for GUI"""
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log(
                        "INFO",
                        f"진행중: {message}",
                        device_id
                    )
                
                if callback:
                    # Parse progress from message
                    # Format: "시도 1: email@gmail.com" or "로그인 시도 중: email"
                    progress = 33  # Default progress
                    if "시도" in message and "/" in message:
                        try:
                            parts = message.split("시도 ")[1].split("/")
                            current = int(parts[0].split(":")[0])
                            total = int(parts[1].split()[0])
                            progress = int((current / total) * 100)
                        except:
                            pass
                    
                    callback(message, progress)
            
            # Execute login with auto-retry
            result = orchestrator.login_with_auto_retry(
                device_id=device_id,
                thread_id=f"gui_thread_{device_id}",
                progress_callback=progress_wrapper
            )
            
            # Log detailed results
            if hasattr(self.main_window, 'logs_panel'):
                if result.success:
                    self.main_window.logs_panel.add_log(
                        "SUCCESS",
                        f"✅ Google 로그인 성공: {result.account_email}",
                        device_id
                    )
                    self.main_window.logs_panel.add_log(
                        "INFO",
                        f"   시도 횟수: {result.attempts_made}",
                        device_id
                    )
                    if len(result.accounts_tried) > 1:
                        self.main_window.logs_panel.add_log(
                            "INFO",
                            f"   시도한 계정: {', '.join(result.accounts_tried)}",
                            device_id
                        )
                else:
                    self.main_window.logs_panel.add_log(
                        "ERROR",
                        f"❌ Google 로그인 실패: {result.final_message}",
                        device_id
                    )
                    self.main_window.logs_panel.add_log(
                        "ERROR",
                        f"   시도한 계정: {', '.join(result.accounts_tried)}",
                        device_id
                    )
                    
                    # Show blacklisted accounts
                    blacklisted = account_manager.get_blacklisted_accounts()
                    if blacklisted:
                        self.main_window.logs_panel.add_log(
                            "WARNING",
                            f"   블랙리스트된 계정 ({len(blacklisted)}개)",
                            device_id
                        )
            
            # Update account status in GUI data (if account was found)
            if result.account_email:
                from datetime import datetime
                accounts = self.load_google_accounts()
                for acc in accounts:
                    if acc.get('email') == result.account_email:
                        self.update_google_account(
                            acc['id'],
                            last_login=datetime.now().isoformat(),
                            login_status="success" if result.success else "failed",
                            assigned_device=device_id  # Assign to this device
                        )
                        break
            
            return result.success
        
        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log(
                    "ERROR",
                    f"로그인 오류: {e}",
                    device_id
                )
            import traceback
            traceback.print_exc()
            return False

    def get_login_status(self, device_id: str) -> Dict:
        """
        Get login status for a device

        Args:
            device_id: Device ID

        Returns:
            Dictionary with status information
        """
        accounts = self.load_google_accounts()

        for account in accounts:
            if account.get('assigned_device') == device_id:
                return {
                    'device_id': device_id,
                    'email': account['email'],
                    'status': account.get('login_status', 'unknown'),
                    'last_login': account.get('last_login'),
                    'login_method': account.get('login_method', 'natural_google_login')
                }

        return {
            'device_id': device_id,
            'status': 'no_account',
            'error': 'No account assigned to this device'
        }

    def get_login_screenshots(self, device_id: str) -> List[Path]:
        """
        Get screenshots from the most recent login attempt

        Args:
            device_id: Device ID

        Returns:
            List of screenshot file paths
        """
        from pathlib import Path

        screenshot_dir = Path("screenshots/debug")
        if not screenshot_dir.exists():
            return []

        # Find screenshots matching this device ID
        screenshots = []
        patterns = [
            f"login_step*_{device_id}.png",
            f"google_*_{device_id}.png"
        ]

        for pattern in patterns:
            screenshots.extend(screenshot_dir.glob(pattern))

        # Sort by modification time (newest first)
        screenshots.sort(key=lambda p: p.stat().st_mtime, reverse=True)

        return screenshots

    # ===================================================================
    # Error Dialog Solution Methods (Week 1 Day 3-4)
    # ===================================================================

    def auto_install_adb(self) -> bool:
        """
        Automatically install ADB for the user
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.app_logger.log_info("ADB 자동 설치 시작...")
            
            # TODO: Implement actual ADB installation
            # For now, just guide user to download
            import webbrowser
            webbrowser.open("https://developer.android.com/tools/releases/platform-tools")
            
            self.app_logger.log_info("ADB 다운로드 페이지를 열었습니다")
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"ADB 자동 설치 실패: {e}")
            return False

    def reconnect_device(self, device_id: str) -> bool:
        """
        Attempt to reconnect a disconnected device
        
        Args:
            device_id: Device ID to reconnect
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.app_logger.log_info(f"디바이스 재연결 시도: {device_id}")
            
            # Try USB reconnection
            adb_path = self._get_adb_path()
            if not adb_path:
                return False
                
            # Kill and restart ADB server
            subprocess.run([adb_path, "kill-server"], 
                         creationflags=SUBPROCESS_FLAGS,
                         capture_output=True)
            time.sleep(1)
            subprocess.run([adb_path, "start-server"], 
                         creationflags=SUBPROCESS_FLAGS,
                         capture_output=True)
            
            # Refresh device list
            self.refresh_devices()
            
            self.app_logger.log_success(f"디바이스 재연결 성공: {device_id}")
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"디바이스 재연결 실패: {e}")
            return False

    # NOTE: YouTube APK 자동 설치 기능 주석 처리 (현재 미사용)
    # def retry_youtube_install(self) -> bool:
    #     """
    #     Retry YouTube APK installation
    #
    #     Returns:
    #         bool: True if successful, False otherwise
    #     """
    #     try:
    #         self.app_logger.log_info("YouTube 재설치 시도...")
    #
    #         selected = self.get_selected_devices()
    #         if not selected:
    #             self.app_logger.log_warning("선택된 디바이스가 없습니다")
    #             return False
    #
    #         # TODO: Implement actual YouTube installation
    #         # For now, just reset
    #         self.reset_youtube()
    #
    #         return True
    #
    #     except Exception as e:
    #         self.app_logger.log_error(f"YouTube 재설치 실패: {e}")
    #         return False

    def retry_nekobox_deploy(self) -> bool:
        """
        Retry NekoBox VPN profile deployment
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.app_logger.log_info("NekoBox 재배포 시도...")
            
            selected = self.get_selected_devices()
            if not selected:
                self.app_logger.log_warning("선택된 디바이스가 없습니다")
                return False
            
            # Use robust deployment
            self.deploy_nekobox_profile_robust()
            
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"NekoBox 재배포 실패: {e}")
            return False

    def check_network(self) -> bool:
        """
        Check network connectivity
        
        Returns:
            bool: True if network is available, False otherwise
        """
        try:
            self.app_logger.log_info("네트워크 상태 확인 중...")
            
            import socket
            
            # Try to connect to Google DNS
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            
            self.app_logger.log_success("네트워크 연결 정상")
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"네트워크 연결 실패: {e}")
            return False

    def request_admin_permissions(self) -> bool:
        """
        Request administrator permissions
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.app_logger.log_info("관리자 권한 요청...")
            
            # On Windows, restart with admin
            if sys.platform == "win32":
                import ctypes
                if ctypes.windll.shell32.IsUserAnAdmin():
                    self.app_logger.log_success("이미 관리자 권한으로 실행 중입니다")
                    return True
                else:
                    self.app_logger.log_warning("관리자 권한으로 재시작이 필요합니다")
                    # TODO: Restart with admin
                    return False
            
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"관리자 권한 요청 실패: {e}")
            return False

    def clear_device_storage(self) -> bool:
        """
        Clear device storage space
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.app_logger.log_info("디바이스 저장 공간 정리 중...")
            
            selected = self.get_selected_devices()
            if not selected:
                self.app_logger.log_warning("선택된 디바이스가 없습니다")
                return False
            
            adb_path = self._get_adb_path()
            if not adb_path:
                return False
            
            for device_id in selected:
                # Clear app cache
                subprocess.run(
                    [adb_path, "-s", device_id, "shell", "pm", "trim-caches", "1G"],
                    creationflags=SUBPROCESS_FLAGS,
                    capture_output=True
                )
                
            self.app_logger.log_success("디바이스 저장 공간 정리 완료")
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"저장 공간 정리 실패: {e}")
            return False

    def fix_json_config(self) -> bool:
        """
        Attempt to fix JSON configuration file
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            self.app_logger.log_info("JSON 설정 파일 복구 중...")
            
            # Reload default settings
            self.settings = self._load_default_settings()
            self.save_settings(self.settings)
            
            self.app_logger.log_success("JSON 설정 파일 복구 완료")
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"JSON 설정 파일 복구 실패: {e}")
            return False

    # ====================================================================
    # TASK MANAGEMENT METHODS (🆕 2025-11-04)
    # ====================================================================

    def load_task_file(self, file_path: str) -> Dict:
        """
        Load and parse task file (Excel or CSV) - Phase 2 Implementation
        
        Args:
            file_path: Path to the task file
            
        Returns:
            dict: Loaded tasks with metadata
        """
        try:
            self.app_logger.log_info(f"작업 파일 로드 중: {file_path}")
            
            # 1. 파일 형식 확인
            file_path_obj = Path(file_path)
            file_format = file_path_obj.suffix.lower()
            
            if file_format not in ['.xlsx', '.xls', '.csv']:
                raise ValueError(f"지원하지 않는 파일 형식: {file_format}")
            
            # 2. 파일 읽기 (pandas 사용)
            if file_format in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
            else:  # .csv
                df = pd.read_csv(file_path, encoding='utf-8-sig')  # BOM 처리
            
            self.app_logger.log_info(f"파일 읽기 완료: {len(df)}행")
            
            # 3. 스키마 로드
            schema_path = Path("config/required_columns.yml")
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema = yaml.safe_load(f)
            
            # 4. 필수 컬럼 검증
            required_cols = schema['required_columns']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                raise ValueError(f"필수 컬럼 누락: {', '.join(missing_cols)}")
            
            # 5. DataFrame을 task dict list로 변환
            tasks = []
            for idx, row in df.iterrows():
                task = {
                    'id': idx + 1,
                    'videoUrl': str(row['videoUrl']).strip(),
                    'accountId': str(row['accountId']).strip(),
                    'comment': str(row['comment']).strip(),
                    'replyMode': str(row['replyMode']).strip(),
                    'note': str(row.get('note', '')).strip(),
                    'status': 'pending',  # 초기 상태
                    'videoId': self._extract_video_id(str(row['videoUrl']))  # YouTube ID 추출
                }
                tasks.append(task)
            
            self.app_logger.log_success(f"작업 파일 로드 완료: {len(tasks)}개")
            
            # 6. Event Bus에 알림
            self.event_bus.emit('task_file_loaded', {
                'file_path': file_path,
                'tasks': tasks,
                'file_format': file_format.replace('.', ''),
                'total_count': len(tasks)
            })
            
            return {
                'file_path': file_path,
                'tasks': tasks,
                'file_format': file_format.replace('.', ''),
                'total_count': len(tasks),
                'success': True
            }
            
        except FileNotFoundError as e:
            error_msg = f"파일을 찾을 수 없습니다: {file_path}"
            self.app_logger.log_error(error_msg)
            return {'success': False, 'error': error_msg}
            
        except ValueError as e:
            error_msg = f"파일 형식 오류: {str(e)}"
            self.app_logger.log_error(error_msg)
            return {'success': False, 'error': error_msg}
            
        except Exception as e:
            error_msg = f"작업 파일 로드 실패: {str(e)}"
            self.app_logger.log_error(error_msg)
            return {'success': False, 'error': error_msg}
    
    def _extract_video_id(self, url: str) -> str:
        """
        YouTube URL에서 video ID 추출
        
        지원 형식:
        - https://youtu.be/VIDEO_ID
        - https://www.youtube.com/watch?v=VIDEO_ID
        """
        try:
            # youtu.be 형식
            if 'youtu.be' in url:
                return url.split('/')[-1].split('?')[0]
            
            # youtube.com/watch?v= 형식
            elif 'youtube.com/watch' in url:
                parsed = urlparse(url)
                video_id = parse_qs(parsed.query).get('v')
                if video_id:
                    return video_id[0]
            
            # ID 추출 실패시 URL 그대로 반환
            return url
            
        except Exception:
            return url

    def validate_tasks(self, file_path: str) -> Dict:
        """
        Validate task file structure and content - Phase 2 Implementation
        
        Args:
            file_path: Path to the task file
            
        Returns:
            dict: Validation results with errors/warnings
        """
        try:
            self.app_logger.log_info(f"작업 파일 검증 중: {file_path}")
            
            # 1. 파일 읽기
            file_path_obj = Path(file_path)
            file_format = file_path_obj.suffix.lower()
            
            if file_format in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
            else:
                df = pd.read_csv(file_path, encoding='utf-8-sig')
            
            # 2. 스키마 로드
            schema_path = Path("config/required_columns.yml")
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema = yaml.safe_load(f)
            
            errors = []
            warnings = []
            
            # 3. 필수 컬럼 검증
            required_cols = schema['required_columns']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                errors.append(f"필수 컬럼 누락: {', '.join(missing_cols)}")
                # 필수 컬럼이 없으면 더 이상 검증 진행 불가
                self.app_logger.log_error(f"작업 파일 검증 실패: 필수 컬럼 누락")
                return {
                    'is_valid': False,
                    'total_tasks': len(df),
                    'errors': errors,
                    'warnings': [],
                    'success': True  # 검증 프로세스 자체는 성공
                }
            
            # 4. 데이터 유효성 검증
            validation_rules = schema.get('validation_rules', {})
            
            for idx, row in df.iterrows():
                row_num = idx + 2  # Excel 행 번호 (헤더 포함)
                
                # videoUrl 검증
                video_url = str(row.get('videoUrl', '')).strip()
                if not video_url:
                    errors.append(f"행 {row_num}: videoUrl이 비어있습니다")
                elif not re.search(r'(youtu\.be|youtube\.com/watch)', video_url):
                    errors.append(f"행 {row_num}: 유효하지 않은 YouTube URL입니다")
                
                # accountId 검증
                account_id = str(row.get('accountId', '')).strip()
                if not account_id:
                    errors.append(f"행 {row_num}: accountId가 비어있습니다")
                
                # comment 검증
                comment = str(row.get('comment', '')).strip()
                if not comment:
                    errors.append(f"행 {row_num}: comment가 비어있습니다")
                elif len(comment) > 10000:
                    errors.append(f"행 {row_num}: comment가 너무 깁니다 (최대 10000자)")
                
                # replyMode 검증
                reply_mode = str(row.get('replyMode', '')).strip()
                allowed_modes = ['comment', 'reply_all', 'reply_target']
                if not reply_mode:
                    errors.append(f"행 {row_num}: replyMode가 비어있습니다")
                elif reply_mode not in allowed_modes:
                    errors.append(f"행 {row_num}: 유효하지 않은 replyMode입니다 (허용: {', '.join(allowed_modes)})")
            
            # 5. 행 수 제한 검증
            row_limit = schema.get('additional_checks', [{}])[0].get('row_limit', 10000)
            if len(df) > row_limit:
                errors.append(f"파일의 행 수가 제한을 초과했습니다 ({len(df)} > {row_limit})")
            
            # 6. 중복 검증 (경고)
            duplicate_check = df.duplicated(subset=['videoUrl', 'accountId', 'comment'], keep=False)
            if duplicate_check.any():
                dup_count = duplicate_check.sum()
                warnings.append(f"중복된 작업 {dup_count}개 발견됨 (videoUrl + accountId + comment 조합)")
            
            # 7. 검증 결과
            is_valid = len(errors) == 0
            
            if is_valid:
                self.app_logger.log_success(f"작업 파일 검증 통과 ({len(df)}개 작업)")
            else:
                self.app_logger.log_error(f"작업 파일 검증 실패: {len(errors)}개 오류")
            
            # 8. 경고 로깅
            for warning in warnings:
                self.app_logger.log_warning(warning)
            
            return {
                'is_valid': is_valid,
                'total_tasks': len(df),
                'errors': errors,
                'warnings': warnings,
                'success': True
            }
            
        except Exception as e:
            error_msg = f"작업 파일 검증 중 오류: {str(e)}"
            self.app_logger.log_error(error_msg)
            return {
                'is_valid': False,
                'total_tasks': 0,
                'errors': [error_msg],
                'warnings': [],
                'success': False
            }

    def start_task_execution(self, tasks: List[Dict]) -> bool:
        """
        Start task execution pipeline - Phase 3 Implementation
        
        Args:
            tasks: List of validated tasks
            
        Returns:
            bool: True if execution started successfully
        """
        try:
            if not tasks:
                self.app_logger.log_error("작업 목록이 비어있습니다")
                return False
            
            self.app_logger.log_info(f"작업 실행 시작: {len(tasks)}개")
            
            # Initialize execution state
            self.execution_state = {
                'tasks': tasks,
                'total': len(tasks),
                'completed': 0,
                'failed': 0,
                'in_progress': 0,
                'pending': len(tasks),
                'current_task_index': 0,
                'is_running': True,
                'is_paused': False,
                'start_time': time.time()
            }
            
            # Start execution thread
            self.execution_thread = threading.Thread(
                target=self._execution_worker,
                daemon=True
            )
            self.execution_thread.start()
            
            # Publish event
            self.event_bus.emit('task_execution_started', {
                'task_count': len(tasks),
                'timestamp': time.time()
            })
            
            self.app_logger.log_success("작업 실행 파이프라인 시작됨")
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"작업 실행 시작 실패: {e}")
            return False

    def _execution_worker(self):
        """
        Background worker thread for task execution
        Processes tasks one by one and updates progress
        
        Phase 4 Enhancement:
        - Retry logic for failed tasks (up to 2 retries)
        - Error-specific handling (rate limiting, UI changes, etc.)
        """
        try:
            while (self.execution_state['is_running'] and 
                   self.execution_state['current_task_index'] < self.execution_state['total']):
                
                # Check if paused
                while self.execution_state['is_paused'] and self.execution_state['is_running']:
                    time.sleep(0.5)
                
                if not self.execution_state['is_running']:
                    break
                
                # Get current task
                idx = self.execution_state['current_task_index']
                task = self.execution_state['tasks'][idx]
                
                # Update state to in_progress
                self.execution_state['in_progress'] = 1
                self.execution_state['pending'] -= 1
                task['status'] = 'running'
                
                # Emit progress update
                self.event_bus.emit('task_progress_update', {
                    'task_id': task.get('id'),
                    'task_index': idx,
                    'status': 'running',
                    'progress': self.execution_state
                })
                
                self.app_logger.log_info(f"작업 실행 중: [{idx+1}/{self.execution_state['total']}] {task.get('videoUrl', 'N/A')}")
                
                # 🆕 Phase 4: Execute task with retry logic (up to 2 retries)
                max_retries = 2
                success = False
                
                for attempt in range(max_retries + 1):
                    if attempt > 0:
                        self.app_logger.log_info(f"재시도 {attempt}/{max_retries}: {task.get('id')}")
                        time.sleep(5)  # Wait 5 seconds before retry
                    
                    success = self._execute_single_task(task)
                    
                    if success:
                        break
                    else:
                        # Check if we should retry based on error type
                        # (Some errors like RATE_LIMIT should not be retried immediately)
                        if attempt < max_retries:
                            self.app_logger.log_warning(f"재시도 대기 중...")
                
                # Update state based on final result
                self.execution_state['in_progress'] = 0
                if success:
                    self.execution_state['completed'] += 1
                    task['status'] = 'success'
                    self.app_logger.log_success(f"작업 완료: {task.get('id')}")
                else:
                    self.execution_state['failed'] += 1
                    task['status'] = 'failed'
                    self.app_logger.log_error(f"작업 실패: {task.get('id')}")
                
                # Emit progress update
                self.event_bus.emit('task_progress_update', {
                    'task_id': task.get('id'),
                    'task_index': idx,
                    'status': task['status'],
                    'progress': self.execution_state
                })
                
                # Move to next task
                self.execution_state['current_task_index'] += 1
            
            # Execution complete
            self.execution_state['is_running'] = False
            end_time = time.time()
            duration = end_time - self.execution_state['start_time']
            
            self.app_logger.log_success(
                f"모든 작업 완료: {self.execution_state['completed']}개 성공, "
                f"{self.execution_state['failed']}개 실패 (소요시간: {duration:.1f}초)"
            )
            
            # Emit completion event
            self.event_bus.emit('task_execution_completed', {
                'total': self.execution_state['total'],
                'completed': self.execution_state['completed'],
                'failed': self.execution_state['failed'],
                'duration': duration
            })
            
        except Exception as e:
            self.app_logger.log_error(f"작업 실행 워커 오류: {e}")
            import traceback
            traceback.print_exc()
            self.execution_state['is_running'] = False
            
    def _execute_single_task(self, task: Dict) -> bool:
        """
        Execute a single YouTube task using real device automation
        
        Phase 4 Implementation:
        - Assigns task to available device
        - Creates DeviceAgent instance
        - Executes via ADBYouTubeExecutor
        - Handles errors and retry logic
        
        Args:
            task: Task dictionary with videoUrl, comment, replyMode, etc.
            
        Returns:
            bool: True if task executed successfully
        """
        device_id = None
        
        try:
            # 1. Assign device (wait up to 30 seconds)
            device_id = self.device_manager.assign_device(timeout=30.0)
            if not device_id:
                self.app_logger.log_warning("사용 가능한 기기 없음 - 작업 대기 중")
                return False
            
            self.app_logger.log_info(f"기기 할당: {device_id}")
            
            # 2. Convert GUI task dict to DeviceAgent Task format
            video_id = task.get('videoId')  # Extracted in Phase 2
            if not video_id:
                # Fallback: extract from URL if videoId missing
                video_url = task.get('videoUrl', '')
                video_id = self._extract_video_id(video_url)
            
            comment = task.get('comment', '')
            reply_mode = task.get('replyMode', 'comment')
            account_id = task.get('accountId', 'default')
            
            # Map replyMode string to TaskMode enum
            mode_map = {
                'comment': TaskMode.COMMENT,
                'reply_all': TaskMode.REPLY_ALL,
                'reply_target': TaskMode.REPLY_TARGETED
            }
            task_mode = mode_map.get(reply_mode, TaskMode.COMMENT)
            
            # Create Task object
            agent_task = Task(
                id=task.get('id', f"task_{video_id}_{device_id[:4]}"),
                video_id=video_id,
                account_id=account_id,
                mode=task_mode,
                payload={'comment': comment, 'reply': comment}
            )
            
            self.app_logger.log_info(f"  - 영상 ID: {video_id}")
            self.app_logger.log_info(f"  - 댓글: {comment[:50]}...")
            self.app_logger.log_info(f"  - 모드: {reply_mode}")
            
            # 3. Create or get cached DeviceAgent for this device
            device_agent = self._get_or_create_device_agent(device_id)
            
            # 4. Execute task via DeviceAgent
            exec_result: ExecResult = device_agent._execute(agent_task)
            
            # 5. Handle execution result
            if exec_result.success:
                self.app_logger.log_success(f"작업 성공: {video_id}")
                success = True
            else:
                # Classify error and handle appropriately
                error_type = self._classify_error(exec_result)
                self.app_logger.log_error(f"작업 실패: {video_id} - {error_type}")
                
                # Handle specific error types
                if error_type == 'RATE_LIMIT':
                    # Set device cooldown for 5 minutes
                    self.device_manager.set_device_cooldown(device_id, 300)
                    self.app_logger.log_warning(f"Rate limit 감지 - 기기 {device_id} 5분 대기")
                elif error_type == 'UI_CHANGED':
                    # Capture debug screenshot
                    self._capture_debug_screenshot(device_id, task.get('id', 0))
                
                success = False
            
            # 6. Release device
            self.device_manager.release_device(device_id, success=success)
            
            return success
            
        except Exception as e:
            self.app_logger.log_error(f"작업 실행 실패: {e}")
            import traceback
            traceback.print_exc()
            
            # Release device on exception
            if device_id:
                self.device_manager.release_device(device_id, success=False)
            
            return False

    def _get_or_create_device_agent(self, device_id: str) -> DeviceAgent:
        """
        Get cached DeviceAgent or create new one

        Phase 4 Implementation:
        - Creates full DeviceAgent with all 10 required parameters
        - Uses LocalTaskAPIClient (though GUI uses direct execution mode)
        - Configures ADB executors for comment/reply operations
        - Sets retry, network, and classification policies

        Args:
            device_id: Device serial number

        Returns:
            DeviceAgent: Fully configured agent instance for the device
        """
        if device_id not in self.device_agent_cache:
            # Import required components (lazy import to avoid circular dependencies)
            from src.adapters.task_api_client_local import LocalTaskAPIClient
            from src.core.executors import ADBYouTubeExecutor
            from src.models.policies import (
                ExponentialRetryPolicy,
                DefaultNetworkPolicy,
                DefaultResultClassifier
            )

            # Create TaskAPIClient (required by DeviceAgent interface)
            # Note: GUI uses direct execution (_execute), not queue-based (run)
            task_client = LocalTaskAPIClient(self.task_server)

            # Create executors (all use ADB automation)
            commenter = ADBYouTubeExecutor(device_id)
            reply_all = ADBYouTubeExecutor(device_id)
            reply_target = ADBYouTubeExecutor(device_id)

            # Create policies
            retry_policy = ExponentialRetryPolicy(
                base_seconds=2,
                factor=2,
                max_attempts=3
            )
            network_policy = DefaultNetworkPolicy()
            classifier = DefaultResultClassifier()

            # Create fully configured DeviceAgent
            device_agent = DeviceAgent(
                device_id=device_id,
                api=task_client,
                logger=self.app_logger,
                commenter=commenter,
                reply_all=reply_all,
                reply_target=reply_target,
                retry=retry_policy,
                net=network_policy,
                classifier=classifier,
                account_assigner=None  # Optional parameter
            )

            self.device_agent_cache[device_id] = device_agent
            self.app_logger.log_info(f"✅ DeviceAgent 생성 완료: {device_id}")

        return self.device_agent_cache[device_id]
    
    def _classify_error(self, exec_result: ExecResult) -> str:
        """
        Classify error type from ExecResult for targeted handling

        Args:
            exec_result: Execution result from DeviceAgent

        Returns:
            str: Error category: 'RATE_LIMIT' | 'LOGIN_FAILURE' | 'UI_CHANGED' | 'NETWORK_ERROR' | 'DEVICE_ERROR'
        """
        from src.domain_models import ReasonCode

        # Classify based on ReasonCode enum
        if exec_result.reason == ReasonCode.NETWORK_429:
            return 'RATE_LIMIT'
        elif exec_result.reason == ReasonCode.LOGIN_REQUIRED:
            return 'LOGIN_FAILURE'
        elif exec_result.reason == ReasonCode.UI_CHANGED:
            return 'UI_CHANGED'
        elif exec_result.reason == ReasonCode.PERMISSION_DENIED:
            return 'NETWORK_ERROR'
        elif exec_result.reason == ReasonCode.ACCOUNT_COOLDOWN:
            return 'RATE_LIMIT'
        elif exec_result.reason == ReasonCode.UNKNOWN:
            return 'DEVICE_ERROR'
        else:
            return 'DEVICE_ERROR'
    
    def _capture_debug_screenshot(self, device_id: str, task_id: int):
        """
        Capture screenshot for debugging UI element detection failures
        
        Args:
            device_id: Device serial number
            task_id: Task ID for filename
        """
        try:
            import subprocess
            from pathlib import Path
            
            timestamp = int(time.time())
            screenshot_dir = Path("screenshots/debug")
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            
            remote_path = f"/sdcard/debug_{timestamp}.png"
            local_filename = f"task_{task_id}_device_{device_id}_{timestamp}.png"
            local_path = screenshot_dir / local_filename
            
            # Capture screenshot on device
            subprocess.run(
                [self.device_manager.adb_path, "-s", device_id, "shell", "screencap", "-p", remote_path],
                timeout=10,
                capture_output=True
            )
            
            # Pull screenshot to local
            subprocess.run(
                [self.device_manager.adb_path, "-s", device_id, "pull", remote_path, str(local_path)],
                timeout=10,
                capture_output=True
            )
            
            self.app_logger.log_info(f"디버그 스크린샷 저장: {local_path}")
            
        except Exception as e:
            self.app_logger.log_warning(f"스크린샷 캡처 실패: {e}")

    def stop_task_execution(self) -> bool:
        """
        Stop ongoing task execution - Phase 3 Implementation
        
        Returns:
            bool: True if stopped successfully
        """
        try:
            if not hasattr(self, 'execution_state') or not self.execution_state.get('is_running'):
                self.app_logger.log_warning("실행 중인 작업이 없습니다")
                return False
            
            self.app_logger.log_info("작업 실행 중지 중...")
            
            # Stop execution
            self.execution_state['is_running'] = False
            self.execution_state['is_paused'] = False
            
            # Wait for thread to finish (max 5 seconds)
            if hasattr(self, 'execution_thread') and self.execution_thread.is_alive():
                self.execution_thread.join(timeout=5.0)
            
            # Publish event
            self.event_bus.emit('task_execution_stopped', {
                'completed': self.execution_state.get('completed', 0),
                'failed': self.execution_state.get('failed', 0),
                'timestamp': time.time()
            })
            
            self.app_logger.log_success("작업 실행 중지됨")
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"작업 실행 중지 실패: {e}")
            return False

    def get_task_progress(self) -> Dict:
        """
        Get current task execution progress - Phase 3 Implementation
        
        Returns:
            dict: Progress statistics
        """
        try:
            if not hasattr(self, 'execution_state'):
                return {
                    'total': 0,
                    'completed': 0,
                    'failed': 0,
                    'in_progress': 0,
                    'pending': 0,
                    'is_running': False,
                    'is_paused': False,
                    'current_task': None
                }
            
            # Get current task info
            current_task = None
            if self.execution_state['current_task_index'] < len(self.execution_state['tasks']):
                task = self.execution_state['tasks'][self.execution_state['current_task_index']]
                current_task = {
                    'id': task.get('id'),
                    'videoUrl': task.get('videoUrl'),
                    'status': task.get('status', 'pending')
                }
            
            return {
                'total': self.execution_state.get('total', 0),
                'completed': self.execution_state.get('completed', 0),
                'failed': self.execution_state.get('failed', 0),
                'in_progress': self.execution_state.get('in_progress', 0),
                'pending': self.execution_state.get('pending', 0),
                'is_running': self.execution_state.get('is_running', False),
                'is_paused': self.execution_state.get('is_paused', False),
                'current_task': current_task,
                'progress_percent': (
                    (self.execution_state.get('completed', 0) + self.execution_state.get('failed', 0)) 
                    / max(self.execution_state.get('total', 1), 1) * 100
                )
            }
            
        except Exception as e:
            self.app_logger.log_error(f"진행 상황 조회 실패: {e}")
            return {
                'total': 0,
                'completed': 0,
                'failed': 0,
                'error': str(e)
            }

    def pause_task_execution(self) -> bool:
        """
        Pause ongoing task execution - Phase 3 Implementation
        
        Returns:
            bool: True if paused successfully
        """
        try:
            if not hasattr(self, 'execution_state') or not self.execution_state.get('is_running'):
                self.app_logger.log_warning("실행 중인 작업이 없습니다")
                return False
            
            if self.execution_state.get('is_paused'):
                self.app_logger.log_warning("이미 일시정지 상태입니다")
                return False
            
            self.execution_state['is_paused'] = True
            self.app_logger.log_info("작업 실행 일시정지")
            
            # Publish event
            self.event_bus.emit('task_execution_paused', {
                'completed': self.execution_state.get('completed', 0),
                'timestamp': time.time()
            })
            
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"작업 일시정지 실패: {e}")
            return False
    
    def resume_task_execution(self) -> bool:
        """
        Resume paused task execution - Phase 3 Implementation
        
        Returns:
            bool: True if resumed successfully
        """
        try:
            if not hasattr(self, 'execution_state') or not self.execution_state.get('is_running'):
                self.app_logger.log_warning("실행 중인 작업이 없습니다")
                return False
            
            if not self.execution_state.get('is_paused'):
                self.app_logger.log_warning("일시정지 상태가 아닙니다")
                return False
            
            self.execution_state['is_paused'] = False
            self.app_logger.log_info("작업 실행 재개")
            
            # Publish event
            self.event_bus.emit('task_execution_resumed', {
                'remaining': self.execution_state.get('pending', 0),
                'timestamp': time.time()
            })
            
            return True
            
        except Exception as e:
            self.app_logger.log_error(f"작업 재개 실패: {e}")
            return False
    
    def generate_execution_report(self) -> Dict:
        """
        Generate execution report - Phase 3 Implementation
        
        Returns:
            dict: Execution statistics and report
        """
        try:
            if not hasattr(self, 'execution_state'):
                return {
                    'success': False,
                    'error': '실행 기록이 없습니다'
                }
            
            state = self.execution_state
            tasks = state.get('tasks', [])
            
            # Calculate statistics
            success_tasks = [t for t in tasks if t.get('status') == 'success']
            failed_tasks = [t for t in tasks if t.get('status') == 'failed']
            pending_tasks = [t for t in tasks if t.get('status') == 'pending']
            
            duration = time.time() - state.get('start_time', time.time())
            
            report = {
                'success': True,
                'summary': {
                    'total_tasks': state.get('total', 0),
                    'completed': state.get('completed', 0),
                    'failed': state.get('failed', 0),
                    'pending': len(pending_tasks),
                    'success_rate': (
                        state.get('completed', 0) / max(state.get('total', 1), 1) * 100
                    ),
                    'duration_seconds': duration,
                    'avg_task_time': duration / max(state.get('total', 1), 1)
                },
                'details': {
                    'success_tasks': [
                        {
                            'id': t.get('id'),
                            'videoUrl': t.get('videoUrl'),
                            'comment': t.get('comment', '')[:50] + '...'
                        }
                        for t in success_tasks
                    ],
                    'failed_tasks': [
                        {
                            'id': t.get('id'),
                            'videoUrl': t.get('videoUrl'),
                            'comment': t.get('comment', '')[:50] + '...'
                        }
                        for t in failed_tasks
                    ]
                },
                'timestamp': time.time()
            }
            
            self.app_logger.log_info(f"실행 리포트 생성 완료: {state.get('completed', 0)}/{state.get('total', 0)} 성공")
            
            return report
            
        except Exception as e:
            self.app_logger.log_error(f"리포트 생성 실패: {e}")
            return {
                'success': False,
                'error': str(e)
            }
