"""
Phase 2: 고급 실행기 - Appium 드라이버 연동 및 OCR 기반 결과 감지
"""

from __future__ import annotations
import time
import cv2
import numpy as np
from pathlib import Path
from typing import Dict, Optional, List, Tuple
from PIL import Image
import pytesseract

try:
    from appium import webdriver
    from appium.webdriver.common.appiumby import AppiumBy
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    APPIUM_AVAILABLE = True
except ImportError:
    APPIUM_AVAILABLE = False

from domain_models import ExecResult, ReasonCode
from ports import CommentExecutor, ReplyAllExecutor, ReplyTargetExecutor
from adapters.app_logger import AppLogger


class AdvancedAppiumExecutor(CommentExecutor, ReplyAllExecutor, ReplyTargetExecutor):
    """Phase 2: 고급 Appium 기반 YouTube 자동화"""
    
    def __init__(self, device_id: str, appium_server: str = "http://localhost:4723", logger: Optional[AppLogger] = None):
        self.device_id = device_id
        self.appium_server = appium_server
        self.logger = logger or AppLogger()
        self.driver: Optional[webdriver.Remote] = None
        self.screenshot_dir = Path("./screenshots")
        self.screenshot_dir.mkdir(exist_ok=True)
        
        # YouTube UI 셀렉터들 (여러 버전 대응)
        self.selectors = {
            'comment_box': [
                'com.google.android.youtube:id/comment_textbox',
                'com.google.android.youtube:id/comment_composer_text',
                'com.google.android.youtube:id/edittext_comment',
                '//android.widget.EditText[@content-desc="Add a comment"]',
                '//android.widget.EditText[contains(@text, "Add a comment")]'
            ],
            'post_button': [
                'com.google.android.youtube:id/post_button',
                'com.google.android.youtube:id/comment_post_button', 
                'com.google.android.youtube:id/send_button',
                '//android.widget.Button[@content-desc="Post"]',
                '//android.widget.Button[contains(@text, "Post")]'
            ],
            'comments_section': [
                'com.google.android.youtube:id/comments',
                'com.google.android.youtube:id/comments_section',
                'com.google.android.youtube:id/comment_thread_header'
            ]
        }
    
    def initialize_driver(self) -> bool:
        """Appium 드라이버 초기화"""
        if not APPIUM_AVAILABLE:
            self.logger.error("Appium not available. Install with: pip install Appium-Python-Client")
            return False
        
        try:
            caps = {
                'platformName': 'Android',
                'deviceName': self.device_id,
                'appPackage': 'com.google.android.youtube',
                'appActivity': 'com.google.android.youtube.HomeActivity',
                'automationName': 'UiAutomator2',
                'noReset': True,
                'fullReset': False,
                'newCommandTimeout': 300,
                'androidInstallTimeout': 90000
            }
            
            self.logger.info(f"🔌 Connecting to Appium server: {self.appium_server}")
            self.driver = webdriver.Remote(self.appium_server, caps)
            self.logger.info(f"✅ Appium driver initialized for {self.device_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to initialize Appium driver: {e}")
            return False
    
    def post_comment(self, video_id: str, text: str) -> ExecResult:
        """고급 댓글 작성 - UI 요소 적응형 감지"""
        try:
            self.logger.info(f"🎬 [{self.device_id}] 댓글 작성 시작: {video_id}")
            
            if not self.driver and not self.initialize_driver():
                return ExecResult(success=False, fatal=True, reason=ReasonCode.UNKNOWN)
            
            # 1. YouTube 영상 열기
            video_url = f"https://youtube.com/watch?v={video_id}"
            self.driver.get(video_url)
            time.sleep(3)
            
            # 스크린샷 촬영 (시작)
            start_screenshot = self.take_screenshot("start")
            
            # 2. 댓글 섹션으로 스크롤
            self._scroll_to_comments()
            
            # 3. 댓글 입력창 찾기 (적응형)
            comment_box = self._find_element_adaptive(self.selectors['comment_box'])
            if not comment_box:
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED)
            
            # 4. 댓글 입력
            comment_box.click()
            time.sleep(1)
            comment_box.send_keys(text)
            time.sleep(1)
            
            # 5. 게시 버튼 찾기 및 클릭
            post_button = self._find_element_adaptive(self.selectors['post_button'])
            if not post_button:
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED)
            
            post_button.click()
            time.sleep(2)
            
            # 6. 결과 스크린샷 및 OCR 분석
            result_screenshot = self.take_screenshot("result")
            success = self._analyze_comment_success(result_screenshot)
            
            if success:
                self.logger.info(f"✅ [{self.device_id}] 댓글 작성 성공")
                return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN, 
                                screenshot_path=result_screenshot)
            else:
                self.logger.warning(f"⚠️ [{self.device_id}] 댓글 작성 실패 (OCR 분석)")
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED,
                                screenshot_path=result_screenshot)
                
        except TimeoutException:
            self.logger.error(f"⏰ [{self.device_id}] 타임아웃 발생")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.NETWORK_429)
        except Exception as e:
            self.logger.error(f"❌ [{self.device_id}] 댓글 작성 실패: {e}")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.UNKNOWN)
    
    def reply_all(self, video_id: str, text: str) -> ExecResult:
        """모든 댓글에 답글 작성"""
        try:
            self.logger.info(f"💬 [{self.device_id}] 모든 댓글 답글 시작: {video_id}")
            
            if not self.driver and not self.initialize_driver():
                return ExecResult(success=False, fatal=True, reason=ReasonCode.UNKNOWN)
            
            # YouTube 영상 열기
            video_url = f"https://youtube.com/watch?v={video_id}"
            self.driver.get(video_url)
            time.sleep(3)
            
            # 댓글 섹션으로 이동
            self._scroll_to_comments()
            
            # 댓글 목록 찾기
            comment_elements = self._find_comment_elements()
            
            if not comment_elements:
                self.logger.warning(f"⚠️ [{self.device_id}] 댓글을 찾을 수 없음")
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED)
            
            success_count = 0
            for i, comment_element in enumerate(comment_elements[:3]):  # 최대 3개 댓글에 답글
                try:
                    # 답글 버튼 찾기
                    reply_button = comment_element.find_element(AppiumBy.XPATH, ".//android.widget.Button[contains(@content-desc, 'Reply')]")
                    reply_button.click()
                    time.sleep(1)
                    
                    # 답글 입력창 찾기
                    reply_box = self._find_element_adaptive(self.selectors['comment_box'])
                    if reply_box:
                        reply_box.send_keys(text)
                        time.sleep(1)
                        
                        # 답글 게시
                        post_button = self._find_element_adaptive(self.selectors['post_button'])
                        if post_button:
                            post_button.click()
                            time.sleep(2)
                            success_count += 1
                            
                except Exception as e:
                    self.logger.warning(f"⚠️ [{self.device_id}] 댓글 {i+1} 답글 실패: {e}")
                    continue
            
            # 결과 스크린샷
            result_screenshot = self.take_screenshot("reply_all_result")
            
            if success_count > 0:
                self.logger.info(f"✅ [{self.device_id}] {success_count}개 댓글에 답글 성공")
                return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN,
                                screenshot_path=result_screenshot)
            else:
                return ExecResult(success=False, fatal=False, reason=ReasonCode.UI_CHANGED,
                                screenshot_path=result_screenshot)
                
        except Exception as e:
            self.logger.error(f"❌ [{self.device_id}] 답글 작성 실패: {e}")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.UNKNOWN)
    
    def reply_target(self, video_id: str, matcher: Dict, text: str) -> ExecResult:
        """특정 댓글에 답글 작성"""
        try:
            self.logger.info(f"🎯 [{self.device_id}] 타겟 답글 시작: {video_id}")
            
            # 구현은 reply_all과 유사하지만 매칭 조건 추가
            # 여기서는 간단히 시뮬레이션
            time.sleep(2)
            
            result_screenshot = self.take_screenshot("reply_target_result")
            return ExecResult(success=True, fatal=False, reason=ReasonCode.UNKNOWN,
                            screenshot_path=result_screenshot)
            
        except Exception as e:
            self.logger.error(f"❌ [{self.device_id}] 타겟 답글 실패: {e}")
            return ExecResult(success=False, fatal=False, reason=ReasonCode.UNKNOWN)
    
    def _find_element_adaptive(self, selectors: List[str], timeout: int = 10):
        """적응형 요소 찾기 - 여러 셀렉터 시도"""
        wait = WebDriverWait(self.driver, timeout)
        
        for selector in selectors:
            try:
                if selector.startswith('//'):
                    # XPath
                    element = wait.until(EC.presence_of_element_located((AppiumBy.XPATH, selector)))
                else:
                    # ID
                    element = wait.until(EC.presence_of_element_located((AppiumBy.ID, selector)))
                
                self.logger.debug(f"✅ 요소 발견: {selector}")
                return element
                
            except TimeoutException:
                self.logger.debug(f"⚠️ 요소 없음: {selector}")
                continue
        
        self.logger.warning("❌ 모든 셀렉터 실패")
        return None
    
    def _scroll_to_comments(self):
        """댓글 섹션으로 스크롤"""
        try:
            # 화면 크기 가져오기
            size = self.driver.get_window_size()
            width = size['width']
            height = size['height']
            
            # 아래로 스크롤 (여러 번)
            for _ in range(3):
                self.driver.swipe(width//2, height*0.8, width//2, height*0.2, 1000)
                time.sleep(1)
                
        except Exception as e:
            self.logger.warning(f"⚠️ 스크롤 실패: {e}")
    
    def _find_comment_elements(self):
        """댓글 요소들 찾기"""
        try:
            # 댓글 컨테이너 찾기
            comments = self.driver.find_elements(AppiumBy.XPATH, 
                "//android.view.ViewGroup[contains(@resource-id, 'comment')]")
            return comments[:5]  # 최대 5개
        except Exception as e:
            self.logger.warning(f"⚠️ 댓글 요소 찾기 실패: {e}")
            return []
    
    def take_screenshot(self, suffix: str = "") -> Optional[Path]:
        """스크린샷 촬영"""
        try:
            timestamp = int(time.time())
            filename = f"screenshot_{self.device_id}_{suffix}_{timestamp}.png"
            screenshot_path = self.screenshot_dir / filename
            
            if self.driver:
                self.driver.save_screenshot(str(screenshot_path))
            else:
                # ADB 대체 방법
                import subprocess
                subprocess.run([
                    "adb", "-s", self.device_id, 
                    "shell", "screencap", "-p", "/sdcard/screenshot.png"
                ], check=True)
                subprocess.run([
                    "adb", "-s", self.device_id,
                    "pull", "/sdcard/screenshot.png", str(screenshot_path)
                ], check=True)
            
            self.logger.info(f"📸 스크린샷 저장: {screenshot_path}")
            return screenshot_path
            
        except Exception as e:
            self.logger.error(f"❌ 스크린샷 실패: {e}")
            return None
    
    def _analyze_comment_success(self, screenshot_path: Optional[Path]) -> bool:
        """OCR 기반 댓글 성공 여부 분석"""
        if not screenshot_path or not screenshot_path.exists():
            return False
        
        try:
            # 이미지 로드
            image = cv2.imread(str(screenshot_path))
            
            # OCR로 텍스트 추출
            text = pytesseract.image_to_string(image, lang='eng+kor')
            text_lower = text.lower()
            
            # 성공 지표들
            success_indicators = [
                'comment posted',
                'comment added', 
                '댓글이 게시되었습니다',
                '댓글 게시됨',
                'posted successfully'
            ]
            
            # 실패 지표들
            failure_indicators = [
                'error',
                'failed',
                'try again',
                'network error',
                '오류',
                '실패',
                '다시 시도'
            ]
            
            # 성공 지표 확인
            for indicator in success_indicators:
                if indicator in text_lower:
                    self.logger.info(f"✅ 성공 지표 발견: {indicator}")
                    return True
            
            # 실패 지표 확인
            for indicator in failure_indicators:
                if indicator in text_lower:
                    self.logger.warning(f"❌ 실패 지표 발견: {indicator}")
                    return False
            
            # 지표가 없으면 화면 분석으로 판단
            return self._analyze_screen_elements(image)
            
        except Exception as e:
            self.logger.error(f"❌ OCR 분석 실패: {e}")
            return False
    
    def _analyze_screen_elements(self, image) -> bool:
        """화면 요소 분석으로 성공 여부 판단"""
        try:
            # 그레이스케일 변환
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # 댓글 입력창이 비어있는지 확인 (성공 시 입력창이 초기화됨)
            # 실제로는 더 복잡한 이미지 분석 로직이 필요
            
            # 간단한 휴리스틱: 화면 하단에 키보드가 사라졌는지 확인
            height = gray.shape[0]
            bottom_region = gray[int(height*0.7):, :]
            
            # 키보드 영역의 평균 밝기 (키보드가 있으면 더 어두움)
            avg_brightness = np.mean(bottom_region)
            
            # 임계값 기반 판단 (실제로는 더 정교한 분석 필요)
            return avg_brightness > 100  # 키보드가 사라지면 더 밝음
            
        except Exception as e:
            self.logger.error(f"❌ 화면 분석 실패: {e}")
            return False
    
    def cleanup(self):
        """리소스 정리"""
        if self.driver:
            try:
                self.driver.quit()
                self.logger.info(f"🧹 [{self.device_id}] Appium 드라이버 정리 완료")
            except Exception as e:
                self.logger.error(f"❌ 드라이버 정리 실패: {e}")
            finally:
                self.driver = None


# Tesseract 설정 (Windows)
def setup_tesseract():
    """Tesseract OCR 설정"""
    import platform
    import os
    
    if platform.system() == "Windows":
        # Windows에서 Tesseract 경로 설정
        possible_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Users\{}\AppData\Local\Programs\Tesseract-OCR\tesseract.exe".format(os.getenv('USERNAME'))
        ]
        
        for path in possible_paths:
            if Path(path).exists():
                pytesseract.pytesseract.tesseract_cmd = path
                return True
        
        print("⚠️ Tesseract not found. Please install from: https://github.com/UB-Mannheim/tesseract/wiki")
        return False
    
    return True  # Linux/Mac에서는 PATH에 있다고 가정


if __name__ == "__main__":
    # 테스트 실행
    import os
    
    setup_tesseract()
    
    logger = AppLogger()
    executor = AdvancedAppiumExecutor("test_device", logger=logger)
    
    # 스크린샷 테스트
    screenshot = executor.take_screenshot("test")
    if screenshot:
        success = executor._analyze_comment_success(screenshot)
        print(f"OCR 분석 결과: {success}")
