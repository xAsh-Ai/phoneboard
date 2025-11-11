"""
NekoBox 통합 테스트 스크립트
프로필 구성 → VPN 활성화 → PhoneBoard 통합 검증
"""

import time
from typing import List, Dict
from pathlib import Path

from adapters.app_logger import AppLogger
from phoneboard_manager import PhoneBoardManager
from nekobox_profile_manager import NekoBoxProfileManager, ProxyProfile
from nekobox_vpn_controller import NekoBoxVPNController, VPNStatus
from executors import ADBYouTubeExecutor
from policies import NekoBoxNetworkPolicy


class NekoBoxIntegrationTest:
    """NekoBox 통합 테스트"""

    def __init__(self, logger: AppLogger):
        self.logger = logger
        self.phoneboard = PhoneBoardManager(logger)
        self.profile_manager = NekoBoxProfileManager(logger)
        self.vpn_controller = NekoBoxVPNController(logger)

    def run_full_integration_test(
        self,
        device_ids: List[str],
        proxy_server: str,
        proxy_port: int,
        proxy_type: str = "socks"
    ) -> Dict[str, bool]:
        """전체 통합 테스트 실행"""
        try:
            self.logger.info("[TEST] NekoBox 통합 테스트 시작")
            self.logger.info("=" * 60)

            results = {
                'profile_configuration': {},
                'vpn_activation': {},
                'network_verification': {},
                'phoneboard_integration': {}
            }

            # Phase 1: 프로필 구성
            self.logger.info("\n[PHASE 1] 프로필 구성 테스트")
            self.logger.info("-" * 60)

            profile = ProxyProfile(
                name="PhoneBoard_Test_Proxy",
                proxy_type=proxy_type,
                server=proxy_server,
                port=proxy_port
            )

            profile_results = self.test_profile_configuration(device_ids, profile)
            results['profile_configuration'] = profile_results

            success_count = sum(profile_results.values())
            self.logger.info(f"[PHASE 1] 프로필 구성: {success_count}/{len(device_ids)}대 성공")

            if success_count == 0:
                self.logger.error("[ERROR] 모든 디바이스 프로필 구성 실패")
                return results

            # Phase 2: VPN 활성화
            self.logger.info("\n[PHASE 2] VPN 활성화 테스트")
            self.logger.info("-" * 60)

            vpn_results = self.test_vpn_activation(device_ids)
            results['vpn_activation'] = vpn_results

            success_count = sum(vpn_results.values())
            self.logger.info(f"[PHASE 2] VPN 활성화: {success_count}/{len(device_ids)}대 성공")

            if success_count == 0:
                self.logger.error("[ERROR] 모든 디바이스 VPN 활성화 실패")
                return results

            # Phase 3: 네트워크 검증
            self.logger.info("\n[PHASE 3] 네트워크 연결 검증")
            self.logger.info("-" * 60)

            network_results = self.test_network_verification(device_ids)
            results['network_verification'] = network_results

            success_count = sum(network_results.values())
            self.logger.info(f"[PHASE 3] 네트워크 검증: {success_count}/{len(device_ids)}대 성공")

            # Phase 4: PhoneBoard 통합
            self.logger.info("\n[PHASE 4] PhoneBoard 통합 테스트")
            self.logger.info("-" * 60)

            integration_results = self.test_phoneboard_integration(device_ids)
            results['phoneboard_integration'] = integration_results

            success_count = sum(integration_results.values())
            self.logger.info(f"[PHASE 4] PhoneBoard 통합: {success_count}/{len(device_ids)}대 성공")

            # 전체 결과 요약
            self.print_final_summary(results, device_ids)

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] 통합 테스트 실패: {e}")
            return {}

    def test_profile_configuration(
        self,
        device_ids: List[str],
        profile: ProxyProfile
    ) -> Dict[str, bool]:
        """프로필 구성 테스트"""
        try:
            self.logger.info(f"[TEST] {len(device_ids)}대 디바이스 프로필 구성 중...")

            results = self.profile_manager.configure_all_devices(device_ids, profile)

            # 프로필 존재 검증
            self.logger.info("[VERIFY] 프로필 구성 검증 중...")
            for device_id in device_ids:
                if results.get(device_id, False):
                    # 프로필 존재 확인
                    profile_exists = self.profile_manager.verify_profile_exists(
                        device_id,
                        profile.name
                    )
                    if not profile_exists:
                        self.logger.warning(f"[WARNING] {device_id} 프로필 검증 실패")
                        results[device_id] = False

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] 프로필 구성 테스트 실패: {e}")
            return {device_id: False for device_id in device_ids}

    def test_vpn_activation(self, device_ids: List[str]) -> Dict[str, bool]:
        """VPN 활성화 테스트"""
        try:
            self.logger.info(f"[TEST] {len(device_ids)}대 디바이스 VPN 활성화 중...")

            results = self.vpn_controller.activate_all_devices(device_ids)

            # VPN 상태 검증
            self.logger.info("[VERIFY] VPN 연결 상태 검증 중...")
            time.sleep(3)  # VPN 안정화 대기

            statuses = self.vpn_controller.get_all_devices_status(device_ids)
            for device_id in device_ids:
                if results.get(device_id, False):
                    if statuses.get(device_id) != VPNStatus.CONNECTED:
                        self.logger.warning(f"[WARNING] {device_id} VPN 상태 검증 실패")
                        results[device_id] = False

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] VPN 활성화 테스트 실패: {e}")
            return {device_id: False for device_id in device_ids}

    def test_network_verification(self, device_ids: List[str]) -> Dict[str, bool]:
        """네트워크 연결 검증 테스트"""
        try:
            self.logger.info(f"[TEST] {len(device_ids)}대 디바이스 네트워크 검증 중...")

            results = {}

            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"[{i}/{len(device_ids)}] {device_id} 네트워크 검증...")

                # Ping 테스트
                import subprocess
                ping_result = subprocess.run(
                    ['adb', '-s', device_id, 'shell', 'ping', '-c', '3', '-W', '2', '8.8.8.8'],
                    capture_output=True,
                    text=True,
                    timeout=10
                )

                if ping_result.returncode == 0:
                    self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} 네트워크 연결 정상")
                    results[device_id] = True
                else:
                    self.logger.error(f"[FAIL] [{i}/{len(device_ids)}] {device_id} 네트워크 연결 실패")
                    results[device_id] = False

                time.sleep(1)

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] 네트워크 검증 테스트 실패: {e}")
            return {device_id: False for device_id in device_ids}

    def test_phoneboard_integration(self, device_ids: List[str]) -> Dict[str, bool]:
        """PhoneBoard 통합 테스트"""
        try:
            self.logger.info(f"[TEST] {len(device_ids)}대 디바이스 PhoneBoard 통합 테스트...")

            results = {}

            # NekoBox 통합 Executor 생성
            for i, device_id in enumerate(device_ids, 1):
                self.logger.info(f"[{i}/{len(device_ids)}] {device_id} 통합 테스트 중...")

                try:
                    # NekoBox 활성화된 Executor 생성
                    executor = ADBYouTubeExecutor(
                        device_id=device_id,
                        nekobox_enabled=True,
                        nekobox_controller=self.vpn_controller
                    )

                    # 테스트 댓글 작성 (실제로는 실행하지 않고 검증만)
                    # 실제 YouTube 작업은 사용자가 원할 때 실행
                    self.logger.info(f"[OK] [{i}/{len(device_ids)}] {device_id} Executor 생성 성공")
                    results[device_id] = True

                except Exception as e:
                    self.logger.error(f"[FAIL] [{i}/{len(device_ids)}] {device_id} Executor 생성 실패: {e}")
                    results[device_id] = False

                time.sleep(0.5)

            return results

        except Exception as e:
            self.logger.error(f"[ERROR] PhoneBoard 통합 테스트 실패: {e}")
            return {device_id: False for device_id in device_ids}

    def test_network_policy(self, device_ids: List[str]) -> None:
        """네트워크 정책 테스트"""
        try:
            self.logger.info("\n[TEST] NekoBox 네트워크 정책 테스트")
            self.logger.info("-" * 60)

            # NekoBoxNetworkPolicy 생성
            network_policy = NekoBoxNetworkPolicy(
                cooldown_seconds=30,
                vpn_controller=self.vpn_controller,
                enable_profile_rotation=True
            )

            # VPN 적용 테스트
            test_device = device_ids[0] if device_ids else None
            if test_device:
                self.logger.info(f"[TEST] {test_device} VPN 적용 테스트...")
                network_policy.apply_vpn(test_device)
                time.sleep(2)

                # VPN 상태 확인
                status = self.vpn_controller.get_vpn_status(test_device)
                if status == VPNStatus.CONNECTED:
                    self.logger.info(f"[OK] {test_device} VPN 정책 적용 성공")
                else:
                    self.logger.error(f"[FAIL] {test_device} VPN 정책 적용 실패")

                # 쿨다운 테스트
                self.logger.info(f"[TEST] 쿨다운 정책 테스트...")
                test_account = "test_account_001"
                start_time = time.time()
                network_policy.enforce_cooldown(test_account)
                network_policy.enforce_cooldown(test_account)  # 2번째 호출
                elapsed = time.time() - start_time

                if elapsed >= 30:
                    self.logger.info(f"[OK] 쿨다운 정책 동작 확인 ({elapsed:.1f}초)")
                else:
                    self.logger.warning(f"[WARNING] 쿨다운 정책 미동작 ({elapsed:.1f}초)")

        except Exception as e:
            self.logger.error(f"[ERROR] 네트워크 정책 테스트 실패: {e}")

    def print_final_summary(self, results: Dict, device_ids: List[str]) -> None:
        """최종 결과 요약 출력"""
        try:
            self.logger.info("\n" + "=" * 60)
            self.logger.info("[SUMMARY] NekoBox 통합 테스트 최종 결과")
            self.logger.info("=" * 60)

            phases = [
                ('프로필 구성', 'profile_configuration'),
                ('VPN 활성화', 'vpn_activation'),
                ('네트워크 검증', 'network_verification'),
                ('PhoneBoard 통합', 'phoneboard_integration')
            ]

            for phase_name, phase_key in phases:
                phase_results = results.get(phase_key, {})
                success_count = sum(phase_results.values())
                success_rate = (success_count / len(device_ids) * 100) if len(device_ids) > 0 else 0

                status_emoji = "[OK]" if success_count == len(device_ids) else "[WARNING]"
                self.logger.info(f"{status_emoji} {phase_name}: {success_count}/{len(device_ids)}대 ({success_rate:.1f}%)")

            # 전체 성공률
            all_success = True
            for phase_results in results.values():
                if not all(phase_results.values()):
                    all_success = False
                    break

            self.logger.info("=" * 60)
            if all_success:
                self.logger.info("[SUCCESS] 모든 테스트 통과!")
                self.logger.info("[READY] NekoBox 통합 완료 - YouTube 자동화 준비 완료")
            else:
                self.logger.warning("[WARNING] 일부 테스트 실패")
                self.logger.info("[ACTION] 실패한 디바이스 확인 및 재시도 필요")

            self.logger.info("=" * 60)

        except Exception as e:
            self.logger.error(f"[ERROR] 최종 결과 요약 출력 실패: {e}")


def main():
    """메인 실행 함수"""
    logger = AppLogger()
    phoneboard = PhoneBoardManager(logger)
    integration_test = NekoBoxIntegrationTest(logger)

    print("[TEST] NekoBox 통합 테스트 시스템")
    print("=" * 60)

    # 연결된 디바이스 확인
    device_ids = phoneboard.scan_devices()

    if not device_ids:
        print("[ERROR] 연결된 디바이스가 없습니다!")
        print("[TIP] USB 디버깅이 활성화된 디바이스를 연결하세요")
        return

    print(f"[DEVICE] {len(device_ids)}대 디바이스 발견")
    print("[DEVICE] 디바이스 목록:")
    for i, device_id in enumerate(device_ids, 1):
        print(f"  [{i}] {device_id}")

    # 프록시 설정 입력
    print("\n[INPUT] 프록시 설정을 입력하세요:")
    proxy_server = input("프록시 서버 IP (필수): ").strip()
    if not proxy_server:
        print("[ERROR] 프록시 서버 IP는 필수입니다!")
        return

    proxy_port = input("프록시 포트 (기본: 1080): ").strip() or "1080"
    proxy_type = input("프록시 타입 (socks/http, 기본: socks): ").strip().lower() or "socks"

    print(f"\n[CONFIG] 프록시 설정:")
    print(f"  서버: {proxy_server}:{proxy_port}")
    print(f"  타입: {proxy_type}")

    # 테스트 범위 선택
    print("\n[SELECT] 테스트 범위:")
    print("  [1] 모든 디바이스 전체 테스트 (권장)")
    print("  [2] 특정 디바이스만 테스트")
    print("  [3] 네트워크 정책만 테스트")

    choice = input("\n선택하세요 (1-3): ").strip()

    if choice == "1":
        # 모든 디바이스 전체 테스트
        print("\n[START] 전체 통합 테스트 시작...")
        print("=" * 60)

        results = integration_test.run_full_integration_test(
            device_ids,
            proxy_server,
            int(proxy_port),
            proxy_type
        )

        print("\n[DONE] 통합 테스트 완료")

    elif choice == "2":
        # 특정 디바이스만
        print("\n[DEVICE] 디바이스 목록:")
        for i, device_id in enumerate(device_ids, 1):
            print(f"  [{i}] {device_id}")

        try:
            idx = int(input(f"\n디바이스 선택 (1-{len(device_ids)}): ").strip()) - 1
            if 0 <= idx < len(device_ids):
                selected_devices = [device_ids[idx]]
                print(f"\n[START] {selected_devices[0]} 통합 테스트 시작...")

                results = integration_test.run_full_integration_test(
                    selected_devices,
                    proxy_server,
                    int(proxy_port),
                    proxy_type
                )

                print("\n[DONE] 통합 테스트 완료")
            else:
                print("[ERROR] 잘못된 선택입니다")
        except ValueError:
            print("[ERROR] 숫자를 입력하세요")

    elif choice == "3":
        # 네트워크 정책만 테스트
        print("\n[START] 네트워크 정책 테스트 시작...")
        integration_test.test_network_policy(device_ids)
        print("\n[DONE] 네트워크 정책 테스트 완료")

    else:
        print("[ERROR] 잘못된 선택입니다")


if __name__ == "__main__":
    main()
