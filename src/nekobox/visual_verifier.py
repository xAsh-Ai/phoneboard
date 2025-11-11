"""
OpenCV 기반 시각적 검증 모듈
스크린샷 비교 및 템플릿 매칭으로 추가 검증
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Tuple
import subprocess

from adapters.app_logger import AppLogger


class VisualVerifier:
    """시각적 검증 시스템"""

    def __init__(self, device_id: str, logger: AppLogger):
        self.device_id = device_id
        self.logger = logger
        self.template_dir = Path("coordinate_datasets/visual_templates")
        self.template_dir.mkdir(parents=True, exist_ok=True)

    def capture_screenshot(self) -> Optional[np.ndarray]:
        """스크린샷 캡처 (OpenCV 형식)"""
        try:
            # 임시 파일 경로
            temp_file = Path("/tmp/temp_screenshot.png")

            # 디바이스에서 스크린샷
            result = subprocess.run(
                ["adb", "-s", self.device_id, "shell", "screencap", "-p", "/sdcard/screenshot.png"],
                capture_output=True,
                timeout=10
            )

            if result.returncode != 0:
                return None

            # 로컬로 가져오기
            result = subprocess.run(
                ["adb", "-s", self.device_id, "pull", "/sdcard/screenshot.png", str(temp_file)],
                capture_output=True,
                timeout=10
            )

            if result.returncode != 0 or not temp_file.exists():
                return None

            # OpenCV로 로드
            img = cv2.imread(str(temp_file))

            # 임시 파일 삭제
            if temp_file.exists():
                temp_file.unlink()

            return img

        except Exception as e:
            self.logger.error(f"Screenshot capture error: {e}")
            return None

    def template_match(
        self,
        screenshot: np.ndarray,
        template_path: str,
        threshold: float = 0.8
    ) -> Tuple[bool, float]:
        """템플릿 매칭"""
        try:
            # 템플릿 로드
            template_file = self.template_dir / template_path
            if not template_file.exists():
                self.logger.warning(f"Template not found: {template_file}")
                return False, 0.0

            template = cv2.imread(str(template_file))
            if template is None:
                self.logger.error(f"Failed to load template: {template_file}")
                return False, 0.0

            # 스크린샷이 템플릿보다 작으면 실패
            if (screenshot.shape[0] < template.shape[0] or
                screenshot.shape[1] < template.shape[1]):
                self.logger.warning("Screenshot smaller than template")
                return False, 0.0

            # 템플릿 매칭
            result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

            similarity = max_val
            matched = similarity >= threshold

            self.logger.debug(
                f"Template match: {similarity:.3f} "
                f"(threshold: {threshold}) - {'PASS' if matched else 'FAIL'}"
            )

            return matched, similarity

        except Exception as e:
            self.logger.error(f"Template match error: {e}")
            return False, 0.0

    def find_element_on_screen(
        self,
        screenshot: np.ndarray,
        template_path: str,
        threshold: float = 0.7
    ) -> Optional[Tuple[int, int, int, int]]:
        """화면에서 요소 찾기 (bounds 반환)"""
        try:
            template_file = self.template_dir / template_path
            if not template_file.exists():
                return None

            template = cv2.imread(str(template_file))
            if template is None:
                return None

            # 템플릿 매칭
            result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

            if max_val >= threshold:
                # 템플릿 위치
                x, y = max_loc
                h, w = template.shape[:2]

                # bounds: (x1, y1, x2, y2)
                return (x, y, x + w, y + h)

            return None

        except Exception as e:
            self.logger.error(f"Element find error: {e}")
            return None

    def compare_screenshots(
        self,
        screenshot1: np.ndarray,
        screenshot2: np.ndarray,
        threshold: float = 0.9
    ) -> Tuple[bool, float]:
        """두 스크린샷 비교"""
        try:
            # 크기가 다르면 리사이즈
            if screenshot1.shape != screenshot2.shape:
                screenshot2 = cv2.resize(screenshot2, (screenshot1.shape[1], screenshot1.shape[0]))

            # 구조적 유사도 (SSIM) 계산
            from skimage.metrics import structural_similarity as ssim

            # 그레이스케일 변환
            gray1 = cv2.cvtColor(screenshot1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(screenshot2, cv2.COLOR_BGR2GRAY)

            # SSIM 계산
            similarity = ssim(gray1, gray2)

            similar = similarity >= threshold

            self.logger.debug(
                f"Screenshot similarity: {similarity:.3f} "
                f"(threshold: {threshold}) - {'SIMILAR' if similar else 'DIFFERENT'}"
            )

            return similar, similarity

        except ImportError:
            # scikit-image 없으면 단순 픽셀 비교
            diff = cv2.absdiff(screenshot1, screenshot2)
            non_zero = np.count_nonzero(diff)
            total = diff.size
            similarity = 1.0 - (non_zero / total)

            similar = similarity >= threshold

            return similar, similarity

        except Exception as e:
            self.logger.error(f"Screenshot comparison error: {e}")
            return False, 0.0

    def detect_screen_change(
        self,
        before: np.ndarray,
        after: np.ndarray,
        threshold: float = 0.1
    ) -> Tuple[bool, float]:
        """화면 변화 감지"""
        try:
            # 크기가 다르면 리사이즈
            if before.shape != after.shape:
                after = cv2.resize(after, (before.shape[1], before.shape[0]))

            # 차이 계산
            diff = cv2.absdiff(before, after)

            # 그레이스케일 변환
            gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)

            # 임계값 적용
            _, thresh = cv2.threshold(gray_diff, 30, 255, cv2.THRESH_BINARY)

            # 변화된 픽셀 비율
            changed_pixels = np.count_nonzero(thresh)
            total_pixels = thresh.size
            change_ratio = changed_pixels / total_pixels

            changed = change_ratio >= threshold

            self.logger.debug(
                f"Screen change: {change_ratio:.3f} "
                f"(threshold: {threshold}) - {'CHANGED' if changed else 'SAME'}"
            )

            return changed, change_ratio

        except Exception as e:
            self.logger.error(f"Screen change detection error: {e}")
            return False, 0.0

    def save_template(self, screenshot: np.ndarray, template_name: str) -> bool:
        """템플릿 저장"""
        try:
            template_file = self.template_dir / template_name

            success = cv2.imwrite(str(template_file), screenshot)

            if success:
                self.logger.info(f"Template saved: {template_file}")
                return True
            else:
                self.logger.error(f"Failed to save template: {template_file}")
                return False

        except Exception as e:
            self.logger.error(f"Template save error: {e}")
            return False

    def extract_region(
        self,
        screenshot: np.ndarray,
        bounds: Tuple[int, int, int, int]
    ) -> Optional[np.ndarray]:
        """스크린샷에서 특정 영역 추출"""
        try:
            x1, y1, x2, y2 = bounds

            # 경계 확인
            height, width = screenshot.shape[:2]
            x1 = max(0, min(x1, width))
            y1 = max(0, min(y1, height))
            x2 = max(0, min(x2, width))
            y2 = max(0, min(y2, height))

            if x1 >= x2 or y1 >= y2:
                return None

            # 영역 추출
            region = screenshot[y1:y2, x1:x2]

            return region

        except Exception as e:
            self.logger.error(f"Region extraction error: {e}")
            return None

    def create_template_from_bounds(
        self,
        screenshot: np.ndarray,
        bounds: Tuple[int, int, int, int],
        template_name: str
    ) -> bool:
        """bounds에서 템플릿 생성"""
        try:
            region = self.extract_region(screenshot, bounds)
            if region is None:
                return False

            return self.save_template(region, template_name)

        except Exception as e:
            self.logger.error(f"Template creation error: {e}")
            return False

    def visualize_match(
        self,
        screenshot: np.ndarray,
        template_path: str,
        output_path: str
    ) -> bool:
        """매칭 결과 시각화 (디버그용)"""
        try:
            template_file = self.template_dir / template_path
            if not template_file.exists():
                return False

            template = cv2.imread(str(template_file))
            if template is None:
                return False

            # 템플릿 매칭
            result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

            # 매칭 위치에 사각형 그리기
            h, w = template.shape[:2]
            top_left = max_loc
            bottom_right = (top_left[0] + w, top_left[1] + h)

            output = screenshot.copy()
            cv2.rectangle(output, top_left, bottom_right, (0, 255, 0), 3)

            # 유사도 표시
            text = f"Match: {max_val:.3f}"
            cv2.putText(output, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            # 저장
            cv2.imwrite(output_path, output)

            self.logger.info(f"Match visualization saved: {output_path}")
            return True

        except Exception as e:
            self.logger.error(f"Visualization error: {e}")
            return False


def main():
    """테스트"""
    from adapters.app_logger import AppLogger
    import sys

    if len(sys.argv) < 2:
        print("Usage: python visual_verifier.py <device_id>")
        return

    device_id = sys.argv[1]
    logger = AppLogger()

    verifier = VisualVerifier(device_id, logger)

    print("[TEST] Capturing screenshot...")
    screenshot = verifier.capture_screenshot()

    if screenshot is not None:
        print(f"[OK] Screenshot captured: {screenshot.shape}")

        # 테스트 템플릿 저장
        template_name = "test_template.png"
        if verifier.save_template(screenshot, template_name):
            print(f"[OK] Template saved: {template_name}")

            # 템플릿 매칭 테스트
            matched, similarity = verifier.template_match(screenshot, template_name)
            print(f"[TEST] Template match: {matched} (similarity: {similarity:.3f})")
    else:
        print("[ERROR] Failed to capture screenshot")


if __name__ == "__main__":
    main()
