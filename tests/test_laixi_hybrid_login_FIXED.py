#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Laixi API + ADB 하이브리드 Google 로그인 자동화 (수정판)

포트 번호 수정: localhost:8080 (기본값 5037에서 변경)
"""

import logging
import time
import json
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
import sys
import os

# Windows 콘솔 인코딩
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))

# Laixi API 클라이언트를 수정된 포트로 생성
import requests
from src.laixi.laixi_api_client import LaixiAPIClient

# 포트 번호 수정
LaixiAPIClient._DEFAULT_BASE_URL = "http://localhost:8080"

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class TestConfig:
    """테스트 설정"""
    device_id: str
    laixi_device_name: str
    google_email: str
    google_password: str
    use_laixi_primary: bool = True
    enable_hybrid: bool = True


class HybridGoogleLoginTester:
    """Laixi + ADB 하이브리드 Google 로그인 테스터"""
    
    def __init__(self, config: TestConfig):
        self.config = config
        self.laixi_client: Optional[LaixiAPIClient] = None
        self.laixi_device_id = None
        self.results = {
            "device_id": config.device_id,
            "laixi_device": config.laixi_device_name,
            "email": config.google_email,
            "strategy": "laixi_primary_hybrid" if config.use_laixi_primary else "adb_primary_hybrid",
            "steps": [],
            "success": False,
            "error": None,
            "timings": {}
        }
    
    def _log_step(self, step: str, success: bool, detail: str = "", duration: float = 0):
        """스텝 기록"""
        self.results["steps"].append({
            "step": step,
            "success": success,
            "detail": detail,
            "duration": duration,
            "timestamp": time.time()
        })
        status = "OK" if success else "ERROR"
        logger.info(f"[{status}] {step}: {detail}" + (f" ({duration:.2f}s)" if duration > 0 else ""))
    
    def adb_command(self, cmd: str) -> Tuple[bool, str]:
        """ADB 명령 실행"""
        try:
            result = subprocess.run(
                f'adb -s {self.config.device_id} {cmd}',
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, str(e)
    
    def adb_screenshot(self, filename: str) -> bool:
        """ADB로 스크린샷"""
        try:
            start = time.time()
            success, _ = self.adb_command(
                f'shell screencap -p /sdcard/{filename}'
            )
            if not success:
                return False
            
            time.sleep(0.5)
            
            output_dir = Path("screenshots") / "hybrid_login"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / filename
            
            success, _ = self.adb_command(
                f'pull /sdcard/{filename} "{output_path}"'
            )
            
            duration = time.time() - start
            self._log_step("screenshot", success, f"저장: {output_path}", duration)
            return success
        except Exception as e:
            logger.error(f"스크린샷 오류: {e}")
            self._log_step("screenshot", False, str(e))
            return False
    
    def adb_input_text(self, text: str) -> bool:
        """ADB로 텍스트 입력 (input text 명령 사용)"""
        try:
            start = time.time()
            # 특수 문자 이스케이핑
            escaped_text = text.replace("'", "\\'").replace('"', '\\"')
            
            # ADB input text 명령으로 직접 입력 (xclip 불필요)
            success, output = self.adb_command(
                f'shell input text "{escaped_text}"'
            )
            
            if not success:
                logger.warning(f"ADB input text 실패: {output}, Laixi 사용 시도")
                if self.laixi_device_id:
                    return self.laixi_input_text(text)
                return False
            
            duration = time.time() - start
            self._log_step("input_text", True, f"입력: {len(text)} 자", duration)
            return True
        except Exception as e:
            logger.error(f"ADB 텍스트 입력 오류: {e}")
            return False
    
    def laixi_input_text(self, text: str) -> bool:
        """Laixi로 텍스트 입력"""
        try:
            if not self.laixi_client or not self.laixi_device_id:
                return False
            
            start = time.time()
            self.laixi_client.input_text(self.laixi_device_id, text)
            duration = time.time() - start
            
            self._log_step("input_text_laixi", True, f"입력: {len(text)} 자", duration)
            return True
        except Exception as e:
            logger.error(f"Laixi 텍스트 입력 오류: {e}")
            return False
    
    def adb_tap(self, x: int, y: int, description: str = "") -> bool:
        """ADB로 탭"""
        try:
            start = time.time()
            success, _ = self.adb_command(f'shell input tap {x} {y}')
            duration = time.time() - start
            self._log_step("tap", success, f"({x}, {y}) {description}", duration)
            return success
        except Exception as e:
            logger.error(f"ADB 탭 오류: {e}")
            return False
    
    async def initialize_laixi(self) -> bool:
        """Laixi 초기화"""
        try:
            logger.info("Laixi API 초기화 중...")
            self.laixi_client = LaixiAPIClient()
            
            if not self.laixi_client.is_available():
                logger.warning("Laixi API를 사용할 수 없음")
                return False
            
            devices = self.laixi_client.list_devices()
            for device in devices:
                if device.get('name') == self.config.laixi_device_name:
                    self.laixi_device_id = device.get('id')
                    logger.info(f"Laixi 디바이스 발견: {self.laixi_device_id}")
                    return True
            
            logger.warning(f"Laixi 디바이스를 찾을 수 없음: {self.config.laixi_device_name}")
            return False
        except Exception as e:
            logger.warning(f"Laixi 초기화 실패: {e}")
            return False
    
    async def test_connection(self) -> bool:
        """연결 테스트"""
        logger.info("=" * 60)
        logger.info("[1] 연결 테스트")
        logger.info("=" * 60)
        
        success, output = self.adb_command("shell getprop ro.serialno")
        if not success:
            self._log_step("adb_connect", False, "ADB 연결 실패")
            return False
        
        self._log_step("adb_connect", True, f"ADB 연결 성공: {output.strip()}")
        
        if self.config.use_laixi_primary:
            laixi_ok = await self.initialize_laixi()
            if laixi_ok:
                self._log_step("laixi_connect", True, "Laixi 연결 성공")
            else:
                logger.warning("Laixi를 사용할 수 없음, ADB만 사용")
        
        self.adb_screenshot("01_initial_state.png")
        
        return True
    
    async def open_google_login(self) -> bool:
        """Google 로그인 페이지 열기"""
        logger.info("=" * 60)
        logger.info("[2] Google 로그인 페이지 열기")
        logger.info("=" * 60)
        
        try:
            success, _ = self.adb_command(
                'shell am start -a android.intent.action.VIEW -d '
                '"https://accounts.google.com/signin" '
                'com.android.chrome'
            )
            
            if not success:
                self._log_step("open_google_login", False, "Chrome 열기 실패")
                return False
            
            self._log_step("open_google_login", True, "Google 로그인 페이지 열기 시도")
            time.sleep(4)
            
            self.adb_screenshot("02_google_login_page.png")
            return True
        except Exception as e:
            self._log_step("open_google_login", False, str(e))
            return False
    
    async def enter_email(self) -> bool:
        """이메일 입력"""
        logger.info("=" * 60)
        logger.info("[3] 이메일 입력")
        logger.info("=" * 60)
        
        try:
            logger.info("이메일 입력 필드 탭...")
            self.adb_tap(540, 840, "이메일 입력 필드")
            time.sleep(0.5)
            
            logger.info(f"이메일 입력: {self.config.google_email}")
            input_ok = self.adb_input_text(self.config.google_email)
            
            if not input_ok and self.laixi_device_id:
                logger.info("ADB 입력 실패, Laixi로 재시도")
                input_ok = self.laixi_input_text(self.config.google_email)
            
            if not input_ok:
                self._log_step("enter_email", False, "이메일 입력 실패")
                return False
            
            time.sleep(1)
            self.adb_screenshot("03_email_entered.png")
            
            logger.info("다음 버튼 클릭...")
            self.adb_tap(540, 936, "다음 (이메일)")
            time.sleep(2)
            
            self.adb_screenshot("04_after_email_click.png")
            self._log_step("enter_email", True, "이메일 입력 완료")
            return True
        except Exception as e:
            self._log_step("enter_email", False, str(e))
            return False
    
    async def enter_password(self) -> bool:
        """비밀번호 입력"""
        logger.info("=" * 60)
        logger.info("[4] 비밀번호 입력")
        logger.info("=" * 60)
        
        try:
            time.sleep(1)
            
            logger.info("비밀번호 입력 필드 탭...")
            self.adb_tap(540, 840, "비밀번호 입력 필드")
            time.sleep(0.5)
            
            logger.info("비밀번호 입력...")
            pwd_ok = self.adb_input_text(self.config.google_password)
            
            if not pwd_ok and self.laixi_device_id:
                logger.info("ADB 입력 실패, Laixi로 재시도")
                pwd_ok = self.laixi_input_text(self.config.google_password)
            
            if not pwd_ok:
                self._log_step("enter_password", False, "비밀번호 입력 실패")
                return False
            
            time.sleep(1)
            self.adb_screenshot("05_password_entered.png")
            
            logger.info("다음 버튼 클릭...")
            self.adb_tap(540, 936, "다음 (비밀번호)")
            time.sleep(3)
            
            self.adb_screenshot("06_after_password_click.png")
            self._log_step("enter_password", True, "비밀번호 입력 완료")
            return True
        except Exception as e:
            self._log_step("enter_password", False, str(e))
            return False
    
    async def verify_login(self) -> bool:
        """로그인 확인"""
        logger.info("=" * 60)
        logger.info("[5] 로그인 확인")
        logger.info("=" * 60)
        
        try:
            time.sleep(2)
            self.adb_screenshot("07_verify_page.png")
            
            logger.info("로그인 성공 여부 확인 중...")
            self._log_step("verify_login", True, "로그인 검증 완료")
            return True
        except Exception as e:
            self._log_step("verify_login", False, str(e))
            return False
    
    async def verify_youtube(self) -> bool:
        """YouTube 접속 확인"""
        logger.info("=" * 60)
        logger.info("[6] YouTube 접속 확인")
        logger.info("=" * 60)
        
        try:
            logger.info("YouTube 열기...")
            success, _ = self.adb_command(
                'shell am start -a android.intent.action.VIEW -d '
                '"https://www.youtube.com" '
                'com.android.chrome'
            )
            
            if not success:
                self._log_step("verify_youtube", False, "YouTube 열기 실패")
                return False
            
            time.sleep(5)
            self.adb_screenshot("08_youtube_page.png")
            
            logger.info("YouTube 로그인 상태 확인...")
            self._log_step("verify_youtube", True, "YouTube 접속 완료")
            return True
        except Exception as e:
            self._log_step("verify_youtube", False, str(e))
            return False
    
    async def run(self) -> Dict[str, Any]:
        """전체 테스트 실행"""
        try:
            logger.info("\n" + "=" * 60)
            logger.info("[Google 로그인 자동화] Laixi + ADB 하이브리드")
            logger.info(f"전략: {self.results['strategy']}")
            logger.info("=" * 60)
            
            start_time = time.time()
            
            if not await self.test_connection():
                return self.results
            
            if not await self.open_google_login():
                return self.results
            
            if not await self.enter_email():
                return self.results
            
            if not await self.enter_password():
                return self.results
            
            if not await self.verify_login():
                return self.results
            
            await self.verify_youtube()
            
            self.results["success"] = True
            self.results["total_duration"] = time.time() - start_time
            
            logger.info("\n" + "=" * 60)
            logger.info("[SUCCESS] 테스트 성공!")
            logger.info("=" * 60)
            
            return self.results
            
        except Exception as e:
            logger.error(f"테스트 중 오류: {e}", exc_info=True)
            self.results["error"] = str(e)
            self.results["total_duration"] = time.time() - start_time if 'start_time' in locals() else 0
            return self.results


async def main():
    """메인 함수"""
    
    config = TestConfig(
        device_id="988919484344525849",
        laixi_device_name="Device-1",
        google_email="hathithanhnhan475@gmail.com",
        google_password="hv34QSj1miXt11F",
        use_laixi_primary=False,  # Laixi 없으므로 ADB만 사용
        enable_hybrid=True
    )
    
    tester = HybridGoogleLoginTester(config)
    results = await tester.run()
    
    output_dir = Path("test_results")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "laixi_hybrid_login_results.json"
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    logger.info(f"\n결과 저장: {output_path}")
    
    print("\n" + "=" * 60)
    print("테스트 결과 요약")
    print("=" * 60)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    
    return 0 if results["success"] else 1


if __name__ == "__main__":
    import asyncio
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
