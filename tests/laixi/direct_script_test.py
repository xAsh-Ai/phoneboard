"""
직접 스크립트 실행 테스트
"""

import subprocess
import time

def test_direct_script_execution():
    adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
    device_id = "988919484344525849"  # 첫 번째 디바이스로 테스트
    
    print(f"🧪 {device_id}에서 직접 스크립트 실행 테스트...")
    
    # 1. Laixi 앱 실행
    print("📱 Laixi 앱 실행...")
    subprocess.run([
        adb_path, "-s", device_id,
        "shell", "am", "start", 
        "-n", "youhu.laixijs/.LaixiActivity"
    ], capture_output=True)
    
    time.sleep(3)  # 앱 로딩 대기
    
    # 2. 간단한 테스트 스크립트 생성
    test_script = '''
"auto";
console.show();
console.log("🧪 Laixi 테스트 스크립트 실행됨!");

// 결과 파일 생성
files.write("/sdcard/laixi_test_result.txt", "SUCCESS");

console.log("✅ 테스트 완료 - 결과 파일 생성됨");
console.hide();
'''
    
    # 3. 테스트 스크립트를 디바이스에 저장
    print("📝 테스트 스크립트 생성...")
    with open("temp_test_script.js", "w", encoding="utf-8") as f:
        f.write(test_script)
    
    subprocess.run([
        adb_path, "-s", device_id,
        "push", "temp_test_script.js", "/sdcard/laixi_test.js"
    ], capture_output=True)
    
    # 4. 다양한 방법으로 스크립트 실행 시도
    execution_methods = [
        {
            "name": "Intent 방법 1",
            "command": [
                adb_path, "-s", device_id,
                "shell", "am", "start", 
                "-a", "android.intent.action.VIEW",
                "-d", "file:///sdcard/laixi_test.js",
                "youhu.laixijs"
            ]
        },
        {
            "name": "Intent 방법 2", 
            "command": [
                adb_path, "-s", device_id,
                "shell", "am", "broadcast",
                "-a", "youhu.laixijs.action.script",
                "--es", "script_path", "/sdcard/laixi_test.js"
            ]
        },
        {
            "name": "직접 실행",
            "command": [
                adb_path, "-s", device_id,
                "shell", "node", "/sdcard/laixi_test.js"
            ]
        }
    ]
    
    for method in execution_methods:
        print(f"\n🔄 {method['name']} 시도...")
        result = subprocess.run(method["command"], capture_output=True, text=True)
        print(f"Return code: {result.returncode}")
        if result.stdout:
            print(f"Output: {result.stdout}")
        if result.stderr:
            print(f"Error: {result.stderr}")
        
        # 결과 확인
        time.sleep(5)
        check_result = subprocess.run([
            adb_path, "-s", device_id,
            "shell", "cat", "/sdcard/laixi_test_result.txt"
        ], capture_output=True, text=True)
        
        if check_result.returncode == 0:
            print(f"✅ {method['name']} 성공! 결과: {check_result.stdout}")
            break
        else:
            print(f"❌ {method['name']} 실패 - 결과 파일 없음")
    
    # 정리
    import os
    if os.path.exists("temp_test_script.js"):
        os.remove("temp_test_script.js")

if __name__ == "__main__":
    test_direct_script_execution()








