"""
모든 디바이스에 Laixi 앱 설치
"""

import subprocess
from pathlib import Path

class LaixiAppInstaller:
    def __init__(self):
        self.adb_path = r"C:\Program Files\Laixi\tools\platform-tools\adb.exe"
        self.laixi_apk_path = r"C:\Program Files\Laixi\tools\platform-tools\laixi.apk"
        self.device_ids = [
            '988919484344525849', '98891a424446354950', '988954364953444545',
            '98895a375353353938', '98895a45475043504e', '98895a45554b325652',
            '98895a463343344756', '98896a33495647535a', '98899a44503039374d',
            '9889db45464e485044', '988a1b325757493438', '988a1b33474d505058',
            '988b19394652323039', '988b5a305a48415330', '988b5a364e3737435a',
            '988b5c353651394242'
        ]
    
    def check_apk_exists(self):
        """APK 파일 존재 확인"""
        apk_path = Path(self.laixi_apk_path)
        if apk_path.exists():
            print(f"✅ Laixi APK 파일 발견: {self.laixi_apk_path}")
            return True
        else:
            print(f"❌ Laixi APK 파일 없음: {self.laixi_apk_path}")
            return False
    
    def install_laixi_on_device(self, device_id):
        """특정 디바이스에 Laixi 앱 설치"""
        print(f"📱 {device_id} Laixi 앱 설치 중...")
        
        try:
            # APK 설치
            result = subprocess.run([
                self.adb_path, "-s", device_id,
                "install", "-r", self.laixi_apk_path
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print(f"✅ {device_id} Laixi 앱 설치 완료")
                return True
            else:
                print(f"❌ {device_id} Laixi 앱 설치 실패: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print(f"⏰ {device_id} Laixi 앱 설치 시간 초과")
            return False
        except Exception as e:
            print(f"❌ {device_id} Laixi 앱 설치 오류: {e}")
            return False
    
    def check_laixi_installed(self, device_id):
        """디바이스에 Laixi 앱이 설치되어 있는지 확인"""
        try:
            result = subprocess.run([
                self.adb_path, "-s", device_id,
                "shell", "pm", "list", "packages"
            ], capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                packages = result.stdout.lower()
                # 가능한 패키지명들 확인
                laixi_keywords = ["laixi", "autox", "autojs"]
                for keyword in laixi_keywords:
                    if keyword in packages:
                        print(f"✅ {device_id} Laixi 관련 앱 발견: {keyword}")
                        return True
                
                print(f"❌ {device_id} Laixi 앱 없음")
                return False
            else:
                print(f"❌ {device_id} 패키지 목록 확인 실패")
                return False
                
        except Exception as e:
            print(f"❌ {device_id} 패키지 확인 오류: {e}")
            return False
    
    def install_all_devices(self):
        """모든 디바이스에 Laixi 앱 설치"""
        print("🚀 모든 디바이스에 Laixi 앱 설치 시작...")
        
        # APK 파일 존재 확인
        if not self.check_apk_exists():
            return False
        
        success_count = 0
        total_count = len(self.device_ids)
        
        for device_id in self.device_ids:
            print(f"\n📍 [{success_count + 1}/{total_count}] {device_id}")
            
            # 이미 설치되어 있는지 확인
            if self.check_laixi_installed(device_id):
                print(f"ℹ️ {device_id} Laixi 앱 이미 설치됨")
                success_count += 1
                continue
            
            # 설치 시도
            if self.install_laixi_on_device(device_id):
                success_count += 1
        
        print(f"\n🎉 Laixi 앱 설치 완료: {success_count}/{total_count} 디바이스 성공")
        return success_count == total_count
    
    def grant_permissions(self, device_id):
        """Laixi 앱에 필요한 권한 부여"""
        print(f"🔐 {device_id} Laixi 앱 권한 설정...")
        
        # 가능한 패키지명들
        possible_packages = [
            "com.laixi.autox",
            "org.autojs.autoxjs",
            "com.stardust.autox",
            "com.laixi.app"
        ]
        
        for package in possible_packages:
            try:
                # 접근성 서비스 권한 (가장 중요)
                subprocess.run([
                    self.adb_path, "-s", device_id,
                    "shell", "pm", "grant", package,
                    "android.permission.SYSTEM_ALERT_WINDOW"
                ], capture_output=True, timeout=5)
                
                # 저장소 권한
                subprocess.run([
                    self.adb_path, "-s", device_id,
                    "shell", "pm", "grant", package,
                    "android.permission.WRITE_EXTERNAL_STORAGE"
                ], capture_output=True, timeout=5)
                
                print(f"✅ {device_id} {package} 권한 설정 시도 완료")
                
            except Exception as e:
                print(f"⚠️ {device_id} {package} 권한 설정 실패: {e}")
                continue

def main():
    installer = LaixiAppInstaller()
    
    # 1. 모든 디바이스에 Laixi 앱 설치
    if installer.install_all_devices():
        print("\n🎯 모든 디바이스에 Laixi 앱 설치 완료!")
        
        # 2. 권한 설정
        print("\n🔐 권한 설정 중...")
        for device_id in installer.device_ids:
            installer.grant_permissions(device_id)
        
        print("\n✅ Laixi 앱 설치 및 권한 설정 완료!")
        print("이제 마스터 자동화를 다시 실행할 수 있습니다.")
        
    else:
        print("\n❌ 일부 디바이스에서 Laixi 앱 설치 실패")
        print("수동으로 확인이 필요합니다.")

if __name__ == "__main__":
    main()





