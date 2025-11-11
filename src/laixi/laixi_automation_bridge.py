"""
Python-Laixi 브리지: PhoneBoard 완전 자동화 실행기
"""

import subprocess
import json
import time
from pathlib import Path
from typing import List, Dict

class LaixiAutomationBridge:
    """Laixi 자동화 브리지"""
    
    def __init__(self):
        self.adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        self.device_ids = ['988919484344525849', '98891a424446354950', '988954364953444545', '98895a375353353938', '98895a45475043504e', '98895a45554b325652', '98895a463343344756', '98896a33495647535a', '98899a44503039374d', '9889db45464e485044', '988a1b325757493438', '988a1b33474d505058', '988b19394652323039', '988b5a305a48415330', '988b5a364e3737435a', '988b5c353651394242']
        self.scripts_path = Path("./laixi_scripts")
        
    def deploy_scripts_to_devices(self):
        """스크립트를 모든 디바이스에 배포"""
        print("📱 스크립트를 디바이스에 배포 중...")
        
        for device_id in self.device_ids:
            print(f"📲 {device_id} 스크립트 배포...")
            
            # 디바이스에 스크립트 폴더 생성
            subprocess.run([
                self.adb_path, "-s", device_id, 
                "shell", "mkdir", "-p", "/sdcard/phoneboard_scripts"
            ], capture_output=True)
            
            # 각 스크립트 파일 푸시
            for script_file in self.scripts_path.glob("*.js"):
                subprocess.run([
                    self.adb_path, "-s", device_id,
                    "push", str(script_file), f"/sdcard/phoneboard_scripts/{script_file.name}"
                ], capture_output=True)
            
            print(f"✅ {device_id} 스크립트 배포 완료")
    
    def create_youtube_config(self, youtube_tasks: List[Dict]):
        """YouTube 작업 설정 파일 생성"""
        config = {
            "videos": youtube_tasks
        }
        
        config_content = json.dumps(config, ensure_ascii=False, indent=2)
        
        for device_id in self.device_ids:
            # 임시 파일 생성
            temp_config = Path("temp_youtube_config.json")
            with open(temp_config, 'w', encoding='utf-8') as f:
                f.write(config_content)
            
            # 디바이스에 푸시
            subprocess.run([
                self.adb_path, "-s", device_id,
                "push", str(temp_config), "/sdcard/phoneboard_youtube_config.json"
            ], capture_output=True)
            
            # 임시 파일 삭제
            temp_config.unlink()
    
    def execute_master_automation(self):
        """마스터 자동화 실행"""
        print("🚀 PhoneBoard 마스터 자동화 실행...")
        
        results = {}
        
        for device_id in self.device_ids:
            print(f"🎯 {device_id} 자동화 시작...")
            
            # Laixi를 통한 스크립트 실행 (올바른 패키지명 사용)
            result = subprocess.run([
                self.adb_path, "-s", device_id,
                "shell", "am", "start", 
                "-n", "youhu.laixijs/.external.ScriptIntents$ExecuteIntentActivity",
                "-d", "file:///sdcard/phoneboard_scripts/master_automation.js"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"✅ {device_id} 자동화 스크립트 실행됨")
                results[device_id] = "STARTED"
            else:
                print(f"❌ {device_id} 자동화 스크립트 실행 실패")
                results[device_id] = "FAILED"
        
        return results
    
    def monitor_automation_progress(self, timeout_minutes: int = 30):
        """자동화 진행 상황 모니터링"""
        print(f"👀 자동화 진행 상황 모니터링 (최대 {timeout_minutes}분)...")
        
        start_time = time.time()
        timeout_seconds = timeout_minutes * 60
        
        while time.time() - start_time < timeout_seconds:
            all_completed = True
            
            for device_id in self.device_ids:
                # 결과 파일 확인
                result = subprocess.run([
                    self.adb_path, "-s", device_id,
                    "shell", "cat", "/sdcard/phoneboard_master_result.json"
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    try:
                        device_result = json.loads(result.stdout)
                        success_count = sum(1 for r in device_result["results"] if r["status"] == "SUCCESS")
                        total_steps = device_result["total_steps"]
                        print(f"📊 {device_id}: {success_count}/{total_steps} 단계 완료")
                    except:
                        all_completed = False
                else:
                    all_completed = False
            
            if all_completed:
                print("🎉 모든 디바이스 자동화 완료!")
                break
            
            time.sleep(30)  # 30초마다 확인
        
        return self.get_final_results()
    
    def get_final_results(self):
        """최종 결과 수집"""
        print("📋 최종 결과 수집 중...")
        
        final_results = {}
        
        for device_id in self.device_ids:
            result = subprocess.run([
                self.adb_path, "-s", device_id,
                "shell", "cat", "/sdcard/phoneboard_master_result.json"
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                try:
                    final_results[device_id] = json.loads(result.stdout)
                except:
                    final_results[device_id] = {"status": "PARSE_ERROR"}
            else:
                final_results[device_id] = {"status": "NO_RESULT"}
        
        return final_results

# 사용 예시
if __name__ == "__main__":
    bridge = LaixiAutomationBridge()
    
    # 1. 스크립트 배포
    bridge.deploy_scripts_to_devices()
    
    # 2. YouTube 작업 설정
    youtube_tasks = [
        {
            "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "actions": [
                {"type": "like"},
                {"type": "subscribe"},
                {"type": "comment", "text": "Great video!"},
                {"type": "wait", "seconds": 10}
            ]
        }
    ]
    bridge.create_youtube_config(youtube_tasks)
    
    # 3. 마스터 자동화 실행
    execution_results = bridge.execute_master_automation()
    print("실행 결과:", execution_results)
    
    # 4. 진행 상황 모니터링
    final_results = bridge.monitor_automation_progress()
    print("최종 결과:", json.dumps(final_results, ensure_ascii=False, indent=2))
