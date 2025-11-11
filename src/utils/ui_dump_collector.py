"""
UI 덤프 데이터셋 수집 시스템

UI Automator 작업 시 UI 계층 구조를 자동으로 수집하여 데이터셋화
디버깅, 패턴 학습, 좌표 최적화에 활용
"""

import json
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta


class UIDumpCollector:
    """UI 덤프 자동 수집 및 관리"""

    def __init__(self, config_path: Optional[str] = None):
        """
        Args:
            config_path: 설정 파일 경로 (None이면 기본값 사용)
        """
        self.config = self._load_config(config_path)
        self.base_path = Path(self.config.get("base_path", "ui_dumps"))
        self.base_path.mkdir(parents=True, exist_ok=True)

        # 메타데이터 인덱스 파일
        self.index_file = self.base_path / "metadata.json"
        self.index = self._load_index()

    def save_dump(
        self,
        device_id: str,
        app: str,
        screen: str,
        xml_path: Optional[Path] = None,
        xml_content: Optional[str] = None,
        success: bool = True,
        ui_type: Optional[str] = None,
        operation: Optional[str] = None,
        coordinates_used: Optional[Dict[str, List[int]]] = None,
        method: str = "ui_automator",
        error: Optional[str] = None,
        save_screenshot: bool = None
    ) -> Optional[str]:
        """
        UI 덤프 저장

        Args:
            device_id: 디바이스 ID
            app: 앱 이름 (예: "nekobox", "youtube")
            screen: 화면 이름 (예: "main_screen", "menu_opened")
            xml_path: UI 덤프 XML 파일 경로
            xml_content: UI 덤프 XML 문자열 (xml_path 대신 사용 가능)
            success: 작업 성공 여부
            ui_type: UI 타입 (예: "standard", "tikuultra")
            operation: 수행한 작업 (예: "open_menu", "click_add_server")
            coordinates_used: 사용한 좌표 딕셔너리
            method: 사용한 방법 ("ui_automator", "fixed_coordinates")
            error: 에러 메시지 (실패 시)
            save_screenshot: 스크린샷 저장 여부 (None이면 config 설정 사용)

        Returns:
            dump_id: 저장된 덤프 ID (저장 실패 시 None)
        """
        # 설정 확인
        if not self.config.get("enabled", True):
            return None

        # 성공/실패 필터링
        if success and not self.config.get("save_on_success", False):
            return None
        if not success and not self.config.get("save_on_failure", True):
            return None

        # XML 파일 확인
        if xml_path and not Path(xml_path).exists():
            if xml_content is None:
                return None

        # 타임스탬프 및 dump_id 생성
        timestamp = datetime.now()
        dump_id = f"{timestamp.strftime('%Y%m%d_%H%M%S')}_{device_id[:6]}"

        # 디렉토리 구조 생성
        if success:
            dump_dir = self.base_path / app / screen
        else:
            dump_dir = self.base_path / "failures"

        dump_dir.mkdir(parents=True, exist_ok=True)

        # XML 파일 저장
        xml_filename = f"{dump_id}.xml"
        xml_dest = dump_dir / xml_filename

        try:
            if xml_path:
                shutil.copy(xml_path, xml_dest)
            elif xml_content:
                xml_dest.write_text(xml_content, encoding='utf-8')
            else:
                return None

        except Exception as e:
            print(f"[ERROR] UI 덤프 저장 실패: {e}")
            return None

        # 메타데이터 생성
        metadata = {
            "dump_id": dump_id,
            "timestamp": timestamp.isoformat(),
            "device_id": device_id,
            "app": app,
            "screen": screen,
            "ui_type": ui_type,
            "operation": operation,
            "result": "success" if success else "failed",
            "error": error,
            "coordinates_used": coordinates_used,
            "method": method,
            "xml_file": str(xml_dest.relative_to(self.base_path)),
        }

        # 디바이스 해상도 가져오기 (가능한 경우)
        resolution = self._get_device_resolution(device_id)
        if resolution:
            metadata["resolution"] = resolution

        # 스크린샷 저장 (선택적)
        if save_screenshot is None:
            save_screenshot = self.config.get("save_screenshot", True)

        if save_screenshot:
            screenshot_path = self._save_screenshot(device_id, dump_dir, dump_id)
            if screenshot_path:
                metadata["screenshot"] = str(screenshot_path.relative_to(self.base_path))

        # 메타데이터 JSON 저장
        metadata_file = dump_dir / f"{dump_id}.json"
        metadata_file.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding='utf-8')

        # 인덱스 업데이트
        self._add_to_index(metadata)

        # 오래된 덤프 정리 (설정된 경우)
        self._cleanup_old_dumps()

        print(f"[UI DUMP] 저장 완료: {xml_dest}")
        return dump_id

    def _get_device_resolution(self, device_id: str) -> Optional[str]:
        """디바이스 화면 해상도 가져오기"""
        try:
            result = subprocess.run(
                ['adb', '-s', device_id, 'shell', 'wm', 'size'],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0:
                # "Physical size: 1080x1920" 형식
                for line in result.stdout.split('\n'):
                    if 'Physical size:' in line:
                        return line.split(':')[1].strip()

            return None

        except Exception:
            return None

    def _save_screenshot(self, device_id: str, dump_dir: Path, dump_id: str) -> Optional[Path]:
        """스크린샷 저장"""
        try:
            screenshot_filename = f"{dump_id}.png"
            screenshot_dest = dump_dir / screenshot_filename

            # 디바이스에서 스크린샷 캡처
            subprocess.run(
                ['adb', '-s', device_id, 'shell', 'screencap', '-p', '/sdcard/screenshot_temp.png'],
                capture_output=True,
                timeout=10
            )

            # PC로 전송
            result = subprocess.run(
                ['adb', '-s', device_id, 'pull', '/sdcard/screenshot_temp.png', str(screenshot_dest)],
                capture_output=True,
                timeout=10
            )

            if result.returncode == 0 and screenshot_dest.exists():
                # 임시 파일 삭제
                subprocess.run(
                    ['adb', '-s', device_id, 'shell', 'rm', '/sdcard/screenshot_temp.png'],
                    capture_output=True,
                    timeout=5
                )
                return screenshot_dest

            return None

        except Exception as e:
            print(f"[WARNING] 스크린샷 저장 실패: {e}")
            return None

    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """설정 파일 로드"""
        if config_path is None:
            config_path = "config/ui_dump_config.json"

        config_file = Path(config_path)

        if config_file.exists():
            try:
                return json.loads(config_file.read_text(encoding='utf-8'))
            except Exception as e:
                print(f"[WARNING] 설정 파일 로드 실패, 기본값 사용: {e}")

        # 기본 설정
        return {
            "enabled": True,
            "save_on_success": False,
            "save_on_failure": True,
            "save_screenshot": True,
            "max_dumps_per_screen": 100,
            "auto_cleanup_days": 30,
            "base_path": "ui_dumps"
        }

    def _load_index(self) -> Dict[str, Any]:
        """메타데이터 인덱스 로드"""
        if self.index_file.exists():
            try:
                return json.loads(self.index_file.read_text(encoding='utf-8'))
            except Exception:
                pass

        return {
            "dumps": [],
            "last_updated": None
        }

    def _add_to_index(self, metadata: Dict[str, Any]):
        """인덱스에 메타데이터 추가"""
        self.index["dumps"].append(metadata)
        self.index["last_updated"] = datetime.now().isoformat()

        # 인덱스 저장
        self.index_file.write_text(
            json.dumps(self.index, indent=2, ensure_ascii=False),
            encoding='utf-8'
        )

    def _cleanup_old_dumps(self):
        """오래된 덤프 자동 정리"""
        cleanup_days = self.config.get("auto_cleanup_days")
        if not cleanup_days or cleanup_days <= 0:
            return

        cutoff_date = datetime.now() - timedelta(days=cleanup_days)

        # 인덱스에서 오래된 항목 찾기
        old_dumps = [
            dump for dump in self.index["dumps"]
            if datetime.fromisoformat(dump["timestamp"]) < cutoff_date
        ]

        if not old_dumps:
            return

        print(f"[CLEANUP] {len(old_dumps)}개의 오래된 UI 덤프 정리 중...")

        # 파일 삭제
        for dump in old_dumps:
            xml_file = self.base_path / dump["xml_file"]
            if xml_file.exists():
                xml_file.unlink()

            # JSON 메타데이터 파일
            json_file = xml_file.with_suffix('.json')
            if json_file.exists():
                json_file.unlink()

            # 스크린샷 (있는 경우)
            if "screenshot" in dump:
                screenshot_file = self.base_path / dump["screenshot"]
                if screenshot_file.exists():
                    screenshot_file.unlink()

        # 인덱스 업데이트
        self.index["dumps"] = [
            dump for dump in self.index["dumps"]
            if datetime.fromisoformat(dump["timestamp"]) >= cutoff_date
        ]

        self.index_file.write_text(
            json.dumps(self.index, indent=2, ensure_ascii=False),
            encoding='utf-8'
        )

        print(f"[CLEANUP] 정리 완료: {len(old_dumps)}개 삭제됨")

    def get_dumps_by_app(self, app: str) -> List[Dict[str, Any]]:
        """특정 앱의 모든 덤프 가져오기"""
        return [dump for dump in self.index["dumps"] if dump["app"] == app]

    def get_dumps_by_screen(self, app: str, screen: str) -> List[Dict[str, Any]]:
        """특정 화면의 모든 덤프 가져오기"""
        return [
            dump for dump in self.index["dumps"]
            if dump["app"] == app and dump["screen"] == screen
        ]

    def get_failed_dumps(self) -> List[Dict[str, Any]]:
        """실패한 덤프만 가져오기"""
        return [dump for dump in self.index["dumps"] if dump["result"] == "failed"]

    def get_stats(self) -> Dict[str, Any]:
        """통계 정보 가져오기"""
        total = len(self.index["dumps"])
        if total == 0:
            return {"total": 0}

        success_count = sum(1 for d in self.index["dumps"] if d["result"] == "success")
        failed_count = total - success_count

        apps = {}
        for dump in self.index["dumps"]:
            app = dump["app"]
            if app not in apps:
                apps[app] = {"total": 0, "success": 0, "failed": 0}
            apps[app]["total"] += 1
            if dump["result"] == "success":
                apps[app]["success"] += 1
            else:
                apps[app]["failed"] += 1

        return {
            "total": total,
            "success": success_count,
            "failed": failed_count,
            "success_rate": f"{success_count/total*100:.1f}%",
            "apps": apps
        }


# 전역 수집기 인스턴스 (싱글톤)
_global_collector: Optional[UIDumpCollector] = None


def get_collector() -> UIDumpCollector:
    """전역 수집기 인스턴스 가져오기"""
    global _global_collector
    if _global_collector is None:
        _global_collector = UIDumpCollector()
    return _global_collector


def save_ui_dump(
    device_id: str,
    app: str,
    screen: str,
    xml_path: Optional[Path] = None,
    xml_content: Optional[str] = None,
    **kwargs
) -> Optional[str]:
    """
    UI 덤프 저장 (간편 함수)

    Args:
        device_id: 디바이스 ID
        app: 앱 이름
        screen: 화면 이름
        xml_path: XML 파일 경로
        xml_content: XML 문자열
        **kwargs: 기타 메타데이터

    Returns:
        dump_id: 저장된 덤프 ID
    """
    collector = get_collector()
    return collector.save_dump(
        device_id=device_id,
        app=app,
        screen=screen,
        xml_path=xml_path,
        xml_content=xml_content,
        **kwargs
    )


if __name__ == "__main__":
    # 테스트
    collector = UIDumpCollector()
    print(f"UI 덤프 수집기 초기화 완료")
    print(f"베이스 경로: {collector.base_path}")
    print(f"설정: {json.dumps(collector.config, indent=2)}")
    print(f"\n통계:")
    print(json.dumps(collector.get_stats(), indent=2, ensure_ascii=False))
