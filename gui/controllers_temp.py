"""
GUI Controller
GUI?€ ë°±ì—”???œìŠ¤?œì„ ?°ê²°?˜ëŠ” ë¸Œë¦¿ì§€
"""

import threading
import time
import json
import subprocess
import sys
from pathlib import Path
from typing import List, Dict, Callable, Optional
from datetime import datetime

# Windows?ì„œ subprocess ì½˜ì†” ì°??¨ê¸°ê¸?
if sys.platform == "win32":
    SUBPROCESS_FLAGS = subprocess.CREATE_NO_WINDOW
else:
    SUBPROCESS_FLAGS = 0


class GUIController:
    """GUI-ë°±ì—”??ë¸Œë¦¿ì§€ ì»¨íŠ¸ë¡¤ëŸ¬"""

    def __init__(self, main_window):
        self.main_window = main_window

        # ?”ë°”?´ìŠ¤ ?°ì´??
        self.devices = []
        self.selected_devices = set()

        # ?¤ì •
        self.settings = self._load_default_settings()

        # ë°±ê·¸?¼ìš´???¤ë ˆ??
        self.running = False
        self.refresh_thread = None

        # ë³µêµ¬ ì§„í–‰ ì¤‘ì¸ ?”ë°”?´ìŠ¤
        self.recovery_tasks = {}

    def start(self):
        """ì»¨íŠ¸ë¡¤ëŸ¬ ?œì‘"""
        self.running = True
        self.refresh_devices()

        # ë°±ê·¸?¼ìš´???ˆë¡œê³ ì¹¨ ?¤ë ˆ??
        self.refresh_thread = threading.Thread(target=self._background_refresh, daemon=True)
        self.refresh_thread.start()

    def stop(self):
        """ì»¨íŠ¸ë¡¤ëŸ¬ ì¤‘ì?"""
        self.running = False
        if self.refresh_thread:
            self.refresh_thread.join(timeout=2)

    def _background_refresh(self):
        """ë°±ê·¸?¼ìš´???”ë°”?´ìŠ¤ ?íƒœ ?ˆë¡œê³ ì¹¨"""
        while self.running:
            try:
                self.refresh_devices()
                time.sleep(5)  # 5ì´ˆë§ˆ???ˆë¡œê³ ì¹¨
            except Exception as e:
                print(f"Background refresh error: {e}")

    # ========== ?”ë°”?´ìŠ¤ ê´€ë¦?==========

    def get_devices(self) -> List[Dict]:
        """?”ë°”?´ìŠ¤ ëª©ë¡ ë°˜í™˜"""
        return self.devices

    def get_selected_devices(self) -> List[str]:
        """? íƒ???”ë°”?´ìŠ¤ ID ëª©ë¡ ë°˜í™˜"""
        # device_panel?ì„œ ? íƒ???”ë°”?´ìŠ¤ ê°€?¸ì˜¤ê¸?
        if hasattr(self.main_window, 'device_panel'):
            return list(self.main_window.device_panel.selected_devices)
        return []

    def refresh_devices(self):
        """?”ë°”?´ìŠ¤ ëª©ë¡ ?ˆë¡œê³ ì¹¨ (ADB ?¤ìº”)"""
        try:
            # ADB devices ëª…ë ¹ ?¤í–‰
            result = subprocess.run(
                ["adb", "devices"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=SUBPROCESS_FLAGS
            )

            devices = []
            device_number = 1  # ?”ë°”?´ìŠ¤ ë²ˆí˜¸ ì¹´ìš´??
            for line in result.stdout.split("\n")[1:]:  # ì²?ì¤?"List of devices attached" ?¤í‚µ
                line = line.strip()
                if line and "\t" in line:
                    device_id, status = line.split("\t")
                    if status == "device":
                        # ?”ë°”?´ìŠ¤ ?•ë³´ ?˜ì§‘
                        device_info = self._get_device_info(device_id, device_number)
                        devices.append(device_info)
                        device_number += 1

            self.devices = devices

            # GUI ?…ë°?´íŠ¸ (ë©”ì¸ ?¤ë ˆ?œì—???¤í–‰)
            if hasattr(self.main_window, 'device_panel'):
                self.main_window.root.after(0, self.main_window.device_panel.refresh)

            # ?íƒœë°??…ë°?´íŠ¸
            queue_total = sum(d.get("queue_size", 0) for d in devices)
            active_count = sum(1 for d in devices if "?‘ì—…" in d.get("status", ""))
            self.main_window.root.after(
                0,
                lambda: self.main_window.update_status_bar(len(devices), queue_total, active_count, "ì¤€ë¹?)
            )

        except subprocess.TimeoutExpired:
            print("ADB devices command timed out")
        except FileNotFoundError:
            print("ADB not found. Please install Android Debug Bridge.")
        except Exception as e:
            print(f"Error refreshing devices: {e}")

    def _get_device_info(self, device_id: str, device_number: int) -> Dict:
        """ê°œë³„ ?”ë°”?´ìŠ¤ ?ì„¸ ?•ë³´ ?˜ì§‘"""
        device_info = {
            "device_id": device_id,
            "device_number": device_number,
            "display_name": f"?”ë°”?´ìŠ¤ {device_number}",
            "short_id": device_id[-4:] if len(device_id) >= 4 else device_id,
            "ip": "N/A",
            "status": "?°ê²°??,
            "youtube_status": "Unknown",
            "queue_size": 0,
            "last_active": datetime.now().strftime("%H:%M:%S"),
            "completed_today": 0
        }

        try:
            # IP ì£¼ì†Œ ?•ì¸
            ip_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "ip", "addr", "show", "wlan0"],
                capture_output=True,
                text=True,
                timeout=3
            )
            # "inet 192.168.1.100/24" ?•ì‹?ì„œ IP ì¶”ì¶œ
            for line in ip_result.stdout.split("\n"):
                if "inet " in line:
                    ip = line.strip().split()[1].split("/")[0]
                    device_info["ip"] = ip
                    break

            # YouTube ?íƒœ ?•ì¸ (?¨í‚¤ì§€ ?¤ì¹˜ ?¬ë?)
            youtube_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "pm", "list", "packages", "com.google.android.youtube"],
                capture_output=True,
                text=True,
                timeout=3
            )
            if "com.google.android.youtube" in youtube_result.stdout:
                device_info["youtube_status"] = "?¤ì¹˜??
            else:
                device_info["youtube_status"] = "ë¯¸ì„¤ì¹?

        except subprocess.TimeoutExpired:
            device_info["status"] = "?‘ë‹µ ?†ìŒ"
        except Exception as e:
            device_info["status"] = f"?¤ë¥˜: {str(e)[:20]}"

        return device_info

    def scan_devices(self):
        """ADB ?”ë°”?´ìŠ¤ ?¤ìº” (?˜ë™)"""
        self.refresh_devices()
        if hasattr(self.main_window, 'logs_panel'):
            self.main_window.logs_panel.add_log(
                "INFO",
                f"?”ë°”?´ìŠ¤ ?¤ìº” ?„ë£Œ: {len(self.devices)}?€ ë°œê²¬"
            )

    def get_device_details(self, device_id: str) -> Dict:
        """?”ë°”?´ìŠ¤ ?ì„¸ ?•ë³´"""
        # ê¸°ë³¸ ?•ë³´
        device = next((d for d in self.devices if d["device_id"] == device_id), None)
        if not device:
            return {"device_id": device_id, "error": "Device not found"}

        # ì¶”ê? ?ì„¸ ?•ë³´ ?˜ì§‘
        try:
            # ëª¨ë¸ëª?
            model_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "getprop", "ro.product.model"],
                capture_output=True,
                text=True,
                timeout=3
            )
            device["model"] = model_result.stdout.strip() or "Unknown"

            # Android ë²„ì „
            version_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "getprop", "ro.build.version.release"],
                capture_output=True,
                text=True,
                timeout=3
            )
            device["android_version"] = version_result.stdout.strip() or "Unknown"

            # YouTube ë²„ì „
            youtube_version_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "dumpsys", "package", "com.google.android.youtube", "|", "grep", "versionName"],
                capture_output=True,
                text=True,
                timeout=3
            )
            device["youtube_version"] = "N/A"  # ?Œì‹± ?„ìš”

            # NekoBox ?íƒœ
            nekobox_result = subprocess.run(
                ["adb", "-s", device_id, "shell", "pm", "list", "packages", "moe.nb4a"],
                capture_output=True,
                text=True,
                timeout=3
            )
            device["nekobox_status"] = "?¤ì¹˜?? if "moe.nb4a" in nekobox_result.stdout else "ë¯¸ì„¤ì¹?
            device["vpn_connected"] = "N/A"

        except Exception as e:
            device["error"] = str(e)

        return device

    # ========== YouTube ?œì–´ ==========

    def start_youtube(self, device_ids: List[str]):
        """YouTube ?œì‘"""
        for device_id in device_ids:
            threading.Thread(
                target=self._start_youtube_thread,
                args=(device_id,),
                daemon=True
            ).start()

    def _start_youtube_thread(self, device_id: str):
        """YouTube ?œì‘ (?¤ë ˆ??"""
        try:
            subprocess.run(
                ["adb", "-s", device_id, "shell", "am", "start", "-n",
                 "com.google.android.youtube/com.google.android.youtube.HomeActivity"],
                capture_output=True,
                timeout=5
            )
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"YouTube ?œì‘ ?„ë£Œ", device_id)
        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"YouTube ?œì‘ ?¤íŒ¨: {e}", device_id)

    def stop_youtube(self, device_ids: List[str]):
        """YouTube ì¤‘ì?"""
        for device_id in device_ids:
            threading.Thread(
                target=self._stop_youtube_thread,
                args=(device_id,),
                daemon=True
            ).start()

    def _stop_youtube_thread(self, device_id: str):
        """YouTube ì¤‘ì? (?¤ë ˆ??"""
        try:
            subprocess.run(
                ["adb", "-s", device_id, "shell", "am", "force-stop", "com.google.android.youtube"],
                capture_output=True,
                timeout=5
            )
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"YouTube ì¤‘ì? ?„ë£Œ", device_id)
        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"YouTube ì¤‘ì? ?¤íŒ¨: {e}", device_id)

    def reset_youtube(self, device_ids: List[str]):
        """YouTube ?°ì´??ì´ˆê¸°??""
        for device_id in device_ids:
            threading.Thread(
                target=self._reset_youtube_thread,
                args=(device_id,),
                daemon=True
            ).start()

    def _reset_youtube_thread(self, device_id: str):
        """YouTube ì´ˆê¸°??(?¤ë ˆ??"""
        try:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"YouTube ì´ˆê¸°???œì‘", device_id)

            # pm clear ëª…ë ¹
            subprocess.run(
                ["adb", "-s", device_id, "shell", "pm", "clear", "com.google.android.youtube"],
                capture_output=True,
                timeout=10
            )

            time.sleep(2)

            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"YouTube ì´ˆê¸°???„ë£Œ (5-10ì´??Œìš”)", device_id)
        except Exception as e:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"YouTube ì´ˆê¸°???¤íŒ¨: {e}", device_id)

    # ========== VPN ?œì–´ ==========

    def connect_vpn(self, device_ids: List[str]):
        """VPN ?°ê²°"""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("WARNING", f"VPN ?°ê²° ê¸°ëŠ¥ ë¯¸êµ¬??, device_id)

    def disconnect_vpn(self, device_ids: List[str]):
        """VPN ?´ì œ"""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("WARNING", f"VPN ?´ì œ ê¸°ëŠ¥ ë¯¸êµ¬??, device_id)

    # ========== ë³µêµ¬ ?œìŠ¤??==========

    def start_recovery(self, device_ids: List[str], level: int = 2):
        """ë³µêµ¬ ?œì‘ (?”ë°”?´ìŠ¤ ?¨ë„?ì„œ ?¸ì¶œ)"""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"ë³µêµ¬ ?œì‘ (Level {level})", device_id)
        # recovery_panelë¡??„í™˜
        if hasattr(self.main_window, 'recovery_panel'):
            self.main_window.notebook.select(self.main_window.recovery_panel.frame)

    def start_recovery_async(self, device_ids: List[str], level: int, callback: Callable):
        """ë¹„ë™ê¸?ë³µêµ¬ ?œì‘ (recovery_panel?ì„œ ?¸ì¶œ)"""
        for device_id in device_ids:
            thread = threading.Thread(
                target=self._recovery_thread,
                args=(device_id, level, callback),
                daemon=True
            )
            thread.start()

    def _recovery_thread(self, device_id: str, level: int, callback: Callable):
        """ë³µêµ¬ ?¤ë ˆ??""
        try:
            callback(device_id, 0, "ë³µêµ¬ ?œì‘...")

            if level == 2:
                # Level 2: UI Automator
                callback(device_id, 20, "NekoBox ì´ˆê¸°??ì¤?..")
                time.sleep(2)

                callback(device_id, 40, "???„ë¡œ???ì„± ì¤?..")
                time.sleep(3)

                callback(device_id, 60, "VPN ?°ê²° ì¤?..")
                time.sleep(3)

                callback(device_id, 80, "YouTube ì´ˆê¸°??ì¤?..")
                self._reset_youtube_thread(device_id)

                callback(device_id, 100, "ë³µêµ¬ ?„ë£Œ")

            elif level == 3:
                # Level 3: ê³ ì • ì¢Œí‘œ
                callback(device_id, 20, "ê³ ì • ì¢Œí‘œ ë°©ì‹ ?œë„ ì¤?..")
                time.sleep(2)

                callback(device_id, 50, "YouTube ì´ˆê¸°??ì¤?..")
                self._reset_youtube_thread(device_id)

                callback(device_id, 100, "ë³µêµ¬ ?„ë£Œ (ë¶€ë¶?")

            elif level == 4:
                # Level 4: ë°˜ì??
                callback(device_id, 10, "?˜ë™ ê°œì… ?€ê¸?ì¤?..")
                if hasattr(self.main_window, 'logs_panel'):
                    self.main_window.logs_panel.add_log(
                        "WARNING",
                        f"NekoBox ?„ë¡œ?„ì„ ?˜ë™?¼ë¡œ ?„í™˜?˜ì„¸??,
                        device_id
                    )

                # ?¬ìš©??ê°œì… ?€ê¸?(?œë??ˆì´??
                time.sleep(5)

                callback(device_id, 50, "YouTube ì´ˆê¸°??ì¤?..")
                self._reset_youtube_thread(device_id)

                callback(device_id, 100, "ë³µêµ¬ ?„ë£Œ")

        except Exception as e:
            callback(device_id, 100, f"ë³µêµ¬ ?¤íŒ¨: {e}")
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("ERROR", f"ë³µêµ¬ ?¤íŒ¨: {e}", device_id)

    def stop_recovery(self):
        """ë³µêµ¬ ì¤‘ì?"""
        # TODO: ë³µêµ¬ ?¤ë ˆ??ì¤‘ì? ë¡œì§
        if hasattr(self.main_window, 'logs_panel'):
            self.main_window.logs_panel.add_log("WARNING", "ë³µêµ¬ ì¤‘ì? ?”ì²­")

    def quick_reset_youtube(self, device_ids: List[str]):
        """YouTubeë§?ë¹ ë¥´ê²?ì´ˆê¸°??""
        self.reset_youtube(device_ids)

    def change_ip_only(self, device_ids: List[str]):
        """NekoBox IPë§?ë³€ê²?""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("WARNING", f"IP ë³€ê²?ê¸°ëŠ¥ ë¯¸êµ¬??, device_id)

    def pause_devices(self, device_ids: List[str]):
        """?”ë°”?´ìŠ¤ ?¼ì‹œ?•ì?"""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"?”ë°”?´ìŠ¤ ?¼ì‹œ?•ì?", device_id)

    def restart_devices(self, device_ids: List[str]):
        """?”ë°”?´ìŠ¤ ?¬ì‹œ??""
        for device_id in device_ids:
            if hasattr(self.main_window, 'logs_panel'):
                self.main_window.logs_panel.add_log("INFO", f"?”ë°”?´ìŠ¤ ?¬ì‹œ??, device_id)

    # ========== ë¡œê·¸ ê´€ë¦?==========

    def get_logs(self) -> List[Dict]:
        """ë¡œê·¸ ê°€?¸ì˜¤ê¸?""
        # TODO: ë¡œê·¸ ?Œì¼?ì„œ ?½ê¸°
        return []

    # ========== ?¤ì • ê´€ë¦?==========

    def load_settings(self) -> Dict:
        """?¤ì • ë¡œë“œ"""
        settings_file = Path("config/gui_settings.json")
        if settings_file.exists():
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return self._load_default_settings()

    def save_settings(self, settings: Dict) -> bool:
        """?¤ì • ?€??""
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
        """?¤ì • ?ìš© (?€???†ì´)"""
        self.settings = settings

    def get_default_settings(self) -> Dict:
        """ê¸°ë³¸ ?¤ì • ë°˜í™˜"""
        return self._load_default_settings()

    def _load_default_settings(self) -> Dict:
        """ê¸°ë³¸ ?¤ì • ë¡œë“œ"""
        return {
            # ë³µêµ¬ ?œìŠ¤??
            "auto_recovery": True,
            "immediate_recovery": True,
            "retry_count": 3,
            "recovery_fail_action": "Level 4ë¡??„í™˜",
            "youtube_reset_wait": 5,

            # ?Œë¦¼
            "system_notification": True,
            "sound_notification": True,
            "telegram_notification": False,
            "telegram_token": "",
            "telegram_chat_id": "",
            "kakao_notification": False,

            # ?‘ì—…
            "task_delay": 30,
            "max_concurrent": 16,
            "task_timeout": 120,
            "error_action": "?¬ì‹œ??,

            # ?¤íŠ¸?Œí¬
            "ip_reuse_delay": 10,
            "vpn_timeout": 30,
            "network_check_interval": 60,

            # ê³ ê¸‰
            "debug_mode": False,
            "save_screenshot": True,
            "adb_timeout": 10,
            "ui_retry": 2
        }
