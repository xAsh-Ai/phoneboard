"""
NekoBox 메인 액티비티 기반 실행 및 관리 시스템
바탕화면 아이콘에 의존하지 않고 직접 메인 액티비티를 찾아서 실행
"""

import subprocess
import time
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager


class NekoBoxLauncher:
    """NekoBox 메인 액티비티 기반 실행기"""
    
    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.package_name = "moe.nb4a"
        self.main_activity = None
        self.activity_cache = {}
    
    def discover_main_activity(self, device_id: str) -> Optional[str]:
        """NekoBox의 메인 액티비티 자동 발견"""
        
        if device_id in self.activity_cache:
            return self.activity_cache[device_id]
        
        try:
            self.logger.debug(f"🔍 {device_id} NekoBox 메인 액티비티 탐색 중...")
            
            # 방법 1: 런처 액티비티 찾기
            launcher_result = self._adb_command(
                device_id, 
                f"shell cmd package resolve-activity --brief -c android.intent.category.LAUNCHER {self.package_name}"
            )
            
            if launcher_result.returncode == 0 and launcher_result.stdout.strip():
                # 마지막 줄에서 실제 액티비티 이름 추출
                lines = launcher_result.stdout.strip().split('\n')
                for line in reversed(lines):
                    if "/" in line and self.package_name in line:
                        activity = line.strip()
                        self.activity_cache[device_id] = activity
                        self.logger.debug(f"✅ 런처 액티비티 발견: {activity}")
                        return activity
            
            # 방법 2: dumpsys로 액티비티 목록 분석
            dumpsys_result = self._adb_command(
                device_id,
                f"shell dumpsys package {self.package_name}"
            )
            
            if dumpsys_result.returncode == 0:
                main_activities = self._parse_main_activities(dumpsys_result.stdout)
                if main_activities:
                    # 가장 가능성 높은 메인 액티비티 선택
                    activity = self._select_best_main_activity(main_activities)
                    self.activity_cache[device_id] = activity
                    self.logger.debug(f"✅ 메인 액티비티 발견: {activity}")
                    return activity
            
            # 방법 3: 알려진 패턴으로 추측
            known_patterns = [
                f"{self.package_name}/io.nekohasekai.sagernet.ui.MainActivity",
                f"{self.package_name}/.MainActivity",
                f"{self.package_name}/moe.matsuri.nb4a.MainActivity"
            ]
            
            for pattern in known_patterns:
                if self._verify_activity_exists(device_id, pattern):
                    self.activity_cache[device_id] = pattern
                    self.logger.debug(f"✅ 패턴 매칭 성공: {pattern}")
                    return pattern
            
            self.logger.warning(f"⚠️ {device_id} NekoBox 메인 액티비티를 찾을 수 없음")
            return None
            
        except Exception as e:
            self.logger.error(f"❌ {device_id} 액티비티 탐색 오류: {e}")
            return None
    
    def _parse_main_activities(self, dumpsys_output: str) -> List[str]:
        """dumpsys 출력에서 메인 액티비티들 추출"""
        activities = []
        
        try:
            lines = dumpsys_output.split('\n')
            
            for line in lines:
                # Activity Resolver Table에서 액티비티 찾기
                if 'Activity' in line and self.package_name in line:
                    # 패턴: 68593ef moe.nb4a/io.nekohasekai.sagernet.ui.MainActivity
                    parts = line.strip().split()
                    for part in parts:
                        if self.package_name in part and '/' in part:
                            if part not in activities:
                                activities.append(part)
                            break
        
        except Exception as e:
            self.logger.debug(f"액티비티 파싱 오류: {e}")
        
        return activities
    
    def _select_best_main_activity(self, activities: List[str]) -> str:
        """가장 적합한 메인 액티비티 선택"""
        
        # 우선순위 패턴들
        priority_patterns = [
            'MainActivity',
            'ui.MainActivity', 
            'sagernet.ui.MainActivity',
            'launcher'
        ]
        
        # 우선순위에 따라 선택
        for pattern in priority_patterns:
            for activity in activities:
                if pattern.lower() in activity.lower():
                    return activity
        
        # 패턴이 안 맞으면 첫 번째 액티비티 반환
        return activities[0] if activities else None
    
    def _verify_activity_exists(self, device_id: str, activity: str) -> bool:
        """액티비티가 실제로 존재하는지 확인"""
        try:
            result = self._adb_command(
                device_id,
                f"shell am start -n {activity} --activity-clear-task --activity-single-top"
            )
            
            # 에러 메시지 확인
            if result.returncode == 0 and "Error" not in result.stdout:
                return True
                
        except Exception:
            pass
        
        return False
    
    def launch_nekobox(self, device_id: str) -> bool:
        """NekoBox 실행"""
        
        try:
            # 메인 액티비티 찾기
            main_activity = self.discover_main_activity(device_id)
            
            if not main_activity:
                self.logger.error(f"❌ {device_id} NekoBox 메인 액티비티를 찾을 수 없음")
                return False
            
            self.logger.info(f"🚀 {device_id} NekoBox 실행: {main_activity}")
            
            # 액티비티 실행
            result = self._adb_command(
                device_id,
                f"shell am start -n {main_activity}"
            )
            
            if result.returncode == 0 and "Starting:" in result.stdout:
                self.logger.info(f"✅ {device_id} NekoBox 실행 성공")
                return True
            else:
                self.logger.error(f"❌ {device_id} NekoBox 실행 실패: {result.stdout}")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ {device_id} NekoBox 실행 오류: {e}")
            return False
    
    def check_nekobox_running(self, device_id: str) -> bool:
        """NekoBox 실행 상태 확인"""
        try:
            # 실행 중인 액티비티 확인
            result = self._adb_command(
                device_id,
                "shell dumpsys activity activities | grep 'moe.nb4a'"
            )
            
            return result.returncode == 0 and self.package_name in result.stdout
            
        except Exception:
            return False
    
    def stop_nekobox(self, device_id: str) -> bool:
        """NekoBox 종료"""
        try:
            result = self._adb_command(
                device_id,
                f"shell am force-stop {self.package_name}"
            )
            
            return result.returncode == 0
            
        except Exception:
            return False
    
    def get_nekobox_status(self, device_id: str) -> Dict[str, any]:
        """NekoBox 상태 정보 수집"""
        
        status = {
            'installed': False,
            'main_activity': None,
            'running': False,
            'version': None
        }
        
        try:
            # 설치 확인
            install_result = self._adb_command(
                device_id,
                f"shell pm list packages {self.package_name}"
            )
            
            if install_result.returncode == 0 and self.package_name in install_result.stdout:
                status['installed'] = True
                
                # 메인 액티비티 확인
                main_activity = self.discover_main_activity(device_id)
                status['main_activity'] = main_activity
                
                # 실행 상태 확인
                status['running'] = self.check_nekobox_running(device_id)
                
                # 버전 확인
                version_result = self._adb_command(
                    device_id,
                    f"shell dumpsys package {self.package_name} | grep versionName"
                )
                
                if version_result.returncode == 0:
                    for line in version_result.stdout.split('\n'):
                        if 'versionName=' in line:
                            status['version'] = line.split('versionName=')[1].strip()
                            break
        
        except Exception as e:
            status['error'] = str(e)
        
        return status
    
    def launch_all_devices(self, device_ids: List[str]) -> Dict[str, bool]:
        """모든 디바이스에서 NekoBox 실행"""
        
        self.logger.info(f"🚀 {len(device_ids)}대 디바이스에서 NekoBox 일괄 실행")
        self.logger.info("=" * 60)
        
        results = {}
        
        for i, device_id in enumerate(device_ids, 1):
            self.logger.info(f"📱 [{i}/{len(device_ids)}] {device_id} NekoBox 실행 중...")
            
            try:
                if self.launch_nekobox(device_id):
                    results[device_id] = True
                    self.logger.info(f"✅ [{i}/{len(device_ids)}] {device_id} 실행 성공")
                else:
                    results[device_id] = False
                    self.logger.error(f"❌ [{i}/{len(device_ids)}] {device_id} 실행 실패")
                    
            except Exception as e:
                results[device_id] = False
                self.logger.error(f"❌ [{i}/{len(device_ids)}] {device_id} 실행 오류: {e}")
            
            time.sleep(1)  # 디바이스 간 실행 간격
        
        # 결과 요약
        success_count = sum(results.values())
        self.logger.info(f"\n📊 NekoBox 실행 완료: {success_count}/{len(device_ids)}대 성공")
        
        return results
    
    def status_all_devices(self, device_ids: List[str]) -> Dict[str, Dict]:
        """모든 디바이스의 NekoBox 상태 확인"""
        
        self.logger.info(f"🔍 {len(device_ids)}대 디바이스 NekoBox 상태 확인")
        self.logger.info("=" * 60)
        
        all_status = {}
        
        for i, device_id in enumerate(device_ids, 1):
            self.logger.info(f"📱 [{i}/{len(device_ids)}] {device_id} 상태 확인 중...")
            
            status = self.get_nekobox_status(device_id)
            all_status[device_id] = status
            
            # 상태 출력
            if status.get('installed', False):
                version = status.get('version', 'Unknown')
                running = '🟢 실행중' if status.get('running', False) else '🔴 중지됨'
                activity = status.get('main_activity', 'Unknown')
                
                self.logger.info(f"   ✅ 설치됨 (v{version}) {running}")
                self.logger.info(f"   🎯 메인 액티비티: {activity}")
            else:
                self.logger.warning(f"   ❌ 설치되지 않음")
        
        return all_status
    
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


def main():
    """메인 실행 함수"""
    
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    launcher = NekoBoxLauncher(logger)
    
    print("🚀 NekoBox 메인 액티비티 기반 실행 시스템")
    print("=" * 60)
    
    # 연결된 디바이스 확인
    device_ids = phoneboard.scan_devices()
    
    if not device_ids:
        print("❌ 연결된 디바이스가 없습니다!")
        return
    
    print(f"📱 {len(device_ids)}대 디바이스 발견")
    
    print("\n실행할 작업을 선택하세요:")
    print("   [1] 모든 디바이스 NekoBox 상태 확인")
    print("   [2] 모든 디바이스 NekoBox 실행")
    print("   [3] 특정 디바이스 NekoBox 실행")
    print("   [4] 모든 디바이스 NekoBox 종료")
    
    choice = input("\n선택하세요 (1-4): ").strip()
    
    if choice == "1":
        # 상태 확인
        all_status = launcher.status_all_devices(device_ids)
        
        print("\n📊 NekoBox 상태 요약:")
        installed_count = sum(1 for status in all_status.values() if status.get('installed', False))
        running_count = sum(1 for status in all_status.values() if status.get('running', False))
        
        print(f"   📦 설치됨: {installed_count}/{len(device_ids)}대")
        print(f"   🟢 실행중: {running_count}/{len(device_ids)}대")
        
    elif choice == "2":
        # 모든 디바이스 실행
        results = launcher.launch_all_devices(device_ids)
        
        success_count = sum(results.values())
        if success_count == len(device_ids):
            print("🎉 모든 디바이스에서 NekoBox 실행 완료!")
        else:
            print(f"⚠️ 일부 실행 실패: {success_count}/{len(device_ids)}대 성공")
            
    elif choice == "3":
        # 특정 디바이스 실행
        print("\n📱 디바이스 목록:")
        for i, device_id in enumerate(device_ids, 1):
            print(f"   [{i}] {device_id}")
        
        try:
            idx = int(input(f"\n디바이스 선택 (1-{len(device_ids)}): ").strip()) - 1
            if 0 <= idx < len(device_ids):
                selected_device = device_ids[idx]
                print(f"📱 {selected_device} NekoBox 실행 중...")
                
                if launcher.launch_nekobox(selected_device):
                    print("✅ NekoBox 실행 성공!")
                else:
                    print("❌ NekoBox 실행 실패")
            else:
                print("❌ 잘못된 선택입니다")
        except ValueError:
            print("❌ 숫자를 입력하세요")
            
    elif choice == "4":
        # 모든 디바이스 종료
        print("🛑 모든 디바이스 NekoBox 종료 중...")
        
        stop_results = {}
        for device_id in device_ids:
            stop_results[device_id] = launcher.stop_nekobox(device_id)
        
        success_count = sum(stop_results.values())
        print(f"📊 종료 완료: {success_count}/{len(device_ids)}대")
        
    else:
        print("❌ 잘못된 선택입니다")


if __name__ == "__main__":
    main()
