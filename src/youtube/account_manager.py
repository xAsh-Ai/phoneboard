"""
Google 계정 관리 시스템
계정 정보 안전하게 관리 및 로드
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import os
import threading
import time
from datetime import datetime


@dataclass
class GoogleAccount:
    """Google 계정 정보 - Enhanced with status tracking"""
    email: str
    password: str
    recovery_email: Optional[str] = None
    phone: Optional[str] = None
    device_id: Optional[str] = None  # 할당된 디바이스
    notes: Optional[str] = None
    
    # NEW: Account status tracking
    status: str = "available"  # available, in_use, blacklisted, failed
    blacklist_reason: Optional[str] = None  # 2FA type if blacklisted
    blacklist_timestamp: Optional[str] = None  # ISO format timestamp
    last_used_device: Optional[str] = None  # Last device that used this account
    locked_by_thread: Optional[str] = None  # Thread ID if currently locked
    lock_timestamp: Optional[float] = None  # Time when lock was acquired

    def to_dict(self) -> Dict:
        """딕셔너리로 변환"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> 'GoogleAccount':
        """딕셔너리에서 생성"""
        return cls(**data)
    
    def is_available(self) -> bool:
        """계정이 사용 가능한지 확인"""
        return self.status == "available" and self.blacklist_reason is None
    
    def is_blacklisted(self) -> bool:
        """계정이 블랙리스트에 있는지 확인"""
        return self.status == "blacklisted"
    
    def is_locked(self) -> bool:
        """계정이 현재 잠겨있는지 확인"""
        return self.locked_by_thread is not None


class AccountManager:
    """계정 관리자"""

    def __init__(self, accounts_file: str = "config/google_accounts.json"):
        self.accounts_file = Path(accounts_file)
        self.accounts_file.parent.mkdir(parents=True, exist_ok=True)
        self.accounts: List[GoogleAccount] = []
        
        # NEW: Thread safety for parallel device operations
        self._lock = threading.Lock()
        self._stale_lock_timeout = 300  # 5 minutes in seconds

        # 환경 변수에서도 로드 가능
        self._load_from_env()
        self._load_from_file()

    def _load_from_file(self):
        """파일에서 계정 로드"""
        if not self.accounts_file.exists():
            print(f"⚠️  계정 파일 없음: {self.accounts_file}")
            print("💡 계정 파일 생성 방법:")
            print(f"   1. {self.accounts_file} 파일 생성")
            print("   2. JSON 형식으로 계정 정보 입력:")
            print("""
   {
     "accounts": [
       {
         "email": "account1@gmail.com",
         "password": "password1",
         "device_id": "988919484344525849"
       },
       {
         "email": "account2@gmail.com",
         "password": "password2",
         "device_id": "98891a424446354950"
       }
     ]
   }
            """)
            return

        try:
            with open(self.accounts_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            for account_data in data.get('accounts', []):
                account = GoogleAccount.from_dict(account_data)
                self.accounts.append(account)

            print(f"✅ {len(self.accounts)}개 계정 로드 완료")

        except Exception as e:
            print(f"❌ 계정 파일 로드 실패: {e}")

    def _load_from_env(self):
        """환경 변수에서 계정 로드"""
        # 환경 변수 형식: GOOGLE_ACCOUNT_1=email:password
        i = 1
        while True:
            env_key = f"GOOGLE_ACCOUNT_{i}"
            account_str = os.environ.get(env_key)

            if not account_str:
                break

            try:
                parts = account_str.split(':')
                if len(parts) >= 2:
                    account = GoogleAccount(
                        email=parts[0],
                        password=parts[1],
                        notes=f"From environment variable {env_key}"
                    )
                    self.accounts.append(account)
                    print(f"✅ 환경 변수에서 계정 로드: {account.email}")

            except Exception as e:
                print(f"⚠️  환경 변수 {env_key} 파싱 실패: {e}")

            i += 1

    def get_account_for_device(self, device_id: str) -> Optional[GoogleAccount]:
        """특정 디바이스에 할당된 계정 가져오기"""
        for account in self.accounts:
            if account.device_id == device_id:
                return account
        return None

    def get_all_accounts(self) -> List[GoogleAccount]:
        """모든 계정 가져오기"""
        return self.accounts

    def assign_account_to_device(self, email: str, device_id: str) -> bool:
        """계정을 디바이스에 할당"""
        for account in self.accounts:
            if account.email == email:
                account.device_id = device_id
                self.save_accounts()
                print(f"✅ 계정 {email} → 디바이스 {device_id} 할당")
                return True
        return False

    def save_accounts(self):
        """계정 정보 저장"""
        try:
            data = {
                'accounts': [account.to_dict() for account in self.accounts]
            }

            with open(self.accounts_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            print(f"✅ 계정 정보 저장 완료: {self.accounts_file}")

        except Exception as e:
            print(f"❌ 계정 정보 저장 실패: {e}")

    def create_sample_accounts_file(self):
        """샘플 계정 파일 생성"""
        sample_data = {
            "accounts": [
                {
                    "email": "account1@gmail.com",
                    "password": "password1",
                    "device_id": "988919484344525849",
                    "notes": "디바이스 1번"
                },
                {
                    "email": "account2@gmail.com",
                    "password": "password2",
                    "device_id": "98891a424446354950",
                    "notes": "디바이스 2번"
                },
                {
                    "email": "account3@gmail.com",
                    "password": "password3",
                    "notes": "예비 계정"
                }
            ]
        }

        try:
            with open(self.accounts_file, 'w', encoding='utf-8') as f:
                json.dump(sample_data, f, indent=2, ensure_ascii=False)

            print(f"✅ 샘플 계정 파일 생성: {self.accounts_file}")
            print("⚠️  실제 계정 정보로 수정해주세요!")

        except Exception as e:
            print(f"❌ 샘플 파일 생성 실패: {e}")

    # ===== NEW: Account Pool Management Methods =====
    
    def get_next_available_account(
        self, 
        device_id: str, 
        thread_id: str = None
    ) -> Optional[GoogleAccount]:
        """
        다음 사용 가능한 계정 가져오기 (스레드 안전)
        
        Args:
            device_id: 디바이스 ID
            thread_id: 스레드 ID (선택사항)
        
        Returns:
            사용 가능한 계정 또는 None
        """
        with self._lock:
            # Cleanup stale locks first
            self._cleanup_stale_locks()
            
            # Find first available account
            for account in self.accounts:
                if account.is_available() and not account.is_locked():
                    # Lock this account
                    account.status = "in_use"
                    account.locked_by_thread = thread_id or f"device_{device_id}"
                    account.lock_timestamp = time.time()
                    account.last_used_device = device_id
                    
                    print(f"🔒 계정 할당: {account.email} → 디바이스 {device_id}")
                    self.save_accounts()
                    return account
            
            print(f"⚠️ 사용 가능한 계정 없음 (디바이스: {device_id})")
            return None
    
    def release_account(
        self, 
        email: str, 
        success: bool = True,
        mark_as_failed: bool = False
    ) -> bool:
        """
        계정 잠금 해제
        
        Args:
            email: 계정 이메일
            success: 로그인 성공 여부
            mark_as_failed: 실패로 표시할지 여부
        
        Returns:
            해제 성공 여부
        """
        with self._lock:
            for account in self.accounts:
                if account.email == email:
                    account.locked_by_thread = None
                    account.lock_timestamp = None
                    
                    if mark_as_failed:
                        account.status = "failed"
                    elif success:
                        account.status = "available"
                    
                    print(f"🔓 계정 해제: {email} (성공: {success})")
                    self.save_accounts()
                    return True
            
            return False
    
    def blacklist_account(
        self, 
        email: str, 
        reason: str,
        device_id: str = None
    ) -> bool:
        """
        계정을 블랙리스트에 추가 (2FA 감지 시)
        
        Args:
            email: 계정 이메일
            reason: 블랙리스트 이유 (예: "2FA_SMS_CODE")
            device_id: 디바이스 ID (선택사항)
        
        Returns:
            블랙리스트 추가 성공 여부
        """
        with self._lock:
            for account in self.accounts:
                if account.email == email:
                    account.status = "blacklisted"
                    account.blacklist_reason = reason
                    account.blacklist_timestamp = datetime.now().isoformat()
                    account.locked_by_thread = None
                    account.lock_timestamp = None
                    
                    if device_id:
                        account.last_used_device = device_id
                    
                    print(f"🚫 계정 블랙리스트: {email} (이유: {reason})")
                    self.save_accounts()
                    return True
            
            return False
    
    def unblacklist_account(self, email: str) -> bool:
        """
        계정을 블랙리스트에서 제거 (수동 복구용)
        
        Args:
            email: 계정 이메일
        
        Returns:
            제거 성공 여부
        """
        with self._lock:
            for account in self.accounts:
                if account.email == email and account.is_blacklisted():
                    account.status = "available"
                    account.blacklist_reason = None
                    account.blacklist_timestamp = None
                    
                    print(f"✅ 계정 블랙리스트 해제: {email}")
                    self.save_accounts()
                    return True
            
            return False
    
    def get_account_status(self, email: str) -> Dict:
        """
        계정 상태 정보 가져오기
        
        Args:
            email: 계정 이메일
        
        Returns:
            계정 상태 딕셔너리
        """
        with self._lock:
            for account in self.accounts:
                if account.email == email:
                    return {
                        "email": account.email,
                        "status": account.status,
                        "is_available": account.is_available(),
                        "is_blacklisted": account.is_blacklisted(),
                        "is_locked": account.is_locked(),
                        "blacklist_reason": account.blacklist_reason,
                        "blacklist_timestamp": account.blacklist_timestamp,
                        "last_used_device": account.last_used_device,
                        "locked_by_thread": account.locked_by_thread,
                        "device_id": account.device_id
                    }
            
            return {"error": "Account not found"}
    
    def get_available_accounts_count(self) -> int:
        """사용 가능한 계정 개수"""
        with self._lock:
            return sum(1 for acc in self.accounts if acc.is_available())
    
    def get_blacklisted_accounts(self) -> List[Dict]:
        """블랙리스트된 계정 목록"""
        with self._lock:
            return [
                {
                    "email": acc.email,
                    "reason": acc.blacklist_reason,
                    "timestamp": acc.blacklist_timestamp,
                    "last_device": acc.last_used_device
                }
                for acc in self.accounts 
                if acc.is_blacklisted()
            ]
    
    def _cleanup_stale_locks(self):
        """
        오래된 잠금 해제 (5분 이상 잠겨있는 계정)
        내부 메서드 - _lock이 이미 획득된 상태에서 호출됨
        """
        current_time = time.time()
        
        for account in self.accounts:
            if account.is_locked() and account.lock_timestamp:
                lock_age = current_time - account.lock_timestamp
                
                if lock_age > self._stale_lock_timeout:
                    print(f"⚠️ 오래된 잠금 해제: {account.email} ({lock_age:.0f}초)")
                    account.locked_by_thread = None
                    account.lock_timestamp = None
                    account.status = "available"


if __name__ == "__main__":
    print("=" * 60)
    print("🔐 Google 계정 관리자")
    print("=" * 60)

    manager = AccountManager()

    if not manager.accounts:
        print("\n❌ 로드된 계정이 없습니다.")
        print("📝 샘플 계정 파일을 생성할까요? (y/n): ", end="")

        response = input().strip().lower()
        if response == 'y':
            manager.create_sample_accounts_file()
            print("\n✅ 샘플 파일이 생성되었습니다.")
            print(f"📂 경로: {manager.accounts_file.absolute()}")
            print("\n⚠️  다음 단계:")
            print("1. 파일을 열어서 실제 계정 정보로 수정")
            print("2. 프로그램 재실행")
    else:
        print(f"\n✅ 로드된 계정: {len(manager.accounts)}개\n")

        for i, account in enumerate(manager.accounts, 1):
            print(f"{i}. {account.email}")
            if account.device_id:
                print(f"   → 디바이스: {account.device_id}")
            if account.notes:
                print(f"   → 메모: {account.notes}")
            print()