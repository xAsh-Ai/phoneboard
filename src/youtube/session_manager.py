"""
Session Cookie Manager for PhoneBoard YouTube Automation

Provides secure storage and management of browser session cookies with encryption.
Implements Option 1: Session Cookie Approach for persistent authentication.

Features:
- Encrypted cookie storage using Fernet symmetric encryption
- Automatic key generation and management
- Robust error handling for corrupted/missing files
- Session validation and metadata tracking
- Comprehensive logging of all operations

Author: PhoneBoard Team
Created: 2025-11-06
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from cryptography.fernet import Fernet, InvalidToken


# Custom exceptions
class SessionEncryptionError(Exception):
    """Raised when encryption/decryption operations fail"""
    pass


class SessionStorageError(Exception):
    """Raised when file I/O operations fail"""
    pass


class SessionManager:
    """
    Manages encrypted session cookie storage for YouTube automation.

    Stores browser cookies in encrypted JSON files, one per device.
    Provides methods for saving, loading, validating, and managing sessions.

    Attributes:
        sessions_dir (Path): Directory where session files are stored
        encryption_key (bytes): Fernet encryption key for cookie data
        cipher (Fernet): Fernet cipher instance for encryption/decryption
        logger (logging.Logger): Logger instance for operation tracking

    Example:
        >>> manager = SessionManager()
        >>> cookies = [{"name": "SID", "value": "abc123", "domain": ".youtube.com"}]
        >>> manager.save_session("device_001", cookies)
        True
        >>> loaded = manager.load_session("device_001")
        >>> len(loaded)
        1
    """

    def __init__(self, sessions_dir: str = "sessions"):
        """
        Initialize session manager with encrypted cookie storage.

        Args:
            sessions_dir: Directory path for storing session files.
                         Defaults to "sessions" in project root.

        Raises:
            SessionEncryptionError: If encryption key cannot be loaded or generated
            SessionStorageError: If sessions directory cannot be created
        """
        self.sessions_dir = Path(sessions_dir)
        self.logger = logging.getLogger(__name__)

        # Create sessions directory if it doesn't exist
        try:
            self.sessions_dir.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"Session directory initialized: {self.sessions_dir.absolute()}")
        except Exception as e:
            raise SessionStorageError(f"Failed to create sessions directory: {e}")

        # Initialize encryption
        try:
            self.encryption_key = self._load_or_generate_key()
            self.cipher = Fernet(self.encryption_key)
            self.logger.info("Encryption initialized successfully")
        except Exception as e:
            raise SessionEncryptionError(f"Failed to initialize encryption: {e}")

    def _load_or_generate_key(self) -> bytes:
        """
        Load encryption key from environment or generate new one.

        Returns:
            bytes: Fernet encryption key

        Raises:
            SessionEncryptionError: If key cannot be loaded or generated
        """
        # Try to load from environment variable
        key_str = os.environ.get('PHONEBOARD_SESSION_KEY')

        if key_str:
            try:
                # Validate key format
                key = key_str.encode('utf-8')
                Fernet(key)  # Test key validity
                self.logger.info("Loaded encryption key from environment")
                return key
            except Exception as e:
                self.logger.warning(f"Invalid key in environment: {e}. Generating new key.")

        # Generate new key
        key = Fernet.generate_key()
        self.logger.info("Generated new encryption key")

        # Try to save to .env file
        try:
            self._save_key_to_env(key)
        except Exception as e:
            self.logger.warning(f"Could not save key to .env file: {e}")
            self.logger.warning("Key will be regenerated on next startup. Set PHONEBOARD_SESSION_KEY in environment to persist.")

        return key

    def _save_key_to_env(self, key: bytes) -> None:
        """
        Save encryption key to .env file.

        Args:
            key: Encryption key to save

        Raises:
            SessionStorageError: If .env file cannot be written
        """
        env_path = Path('.env')
        key_str = key.decode('utf-8')

        # Read existing .env content
        existing_lines = []
        if env_path.exists():
            with open(env_path, 'r', encoding='utf-8') as f:
                existing_lines = [line for line in f.readlines()
                                if not line.startswith('PHONEBOARD_SESSION_KEY=')]

        # Append new key
        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(existing_lines)
            f.write(f'\nPHONEBOARD_SESSION_KEY={key_str}\n')

        self.logger.info(f"Saved encryption key to {env_path.absolute()}")

    def _get_session_path(self, device_id: str) -> Path:
        """
        Get file path for device session.

        Args:
            device_id: Device identifier

        Returns:
            Path: Full path to session file
        """
        # Sanitize device_id to prevent path traversal
        safe_device_id = "".join(c for c in device_id if c.isalnum() or c in ('-', '_'))
        return self.sessions_dir / f"{safe_device_id}.json"

    def save_session(self, device_id: str, cookies: List[Dict]) -> bool:
        """
        Save cookies to encrypted JSON file.

        Args:
            device_id: Device identifier
            cookies: List of cookie dictionaries (standard Playwright/Selenium format)

        Returns:
            bool: True if save successful, False otherwise

        Example:
            >>> cookies = [
            ...     {"name": "SID", "value": "abc123", "domain": ".youtube.com"},
            ...     {"name": "HSID", "value": "xyz789", "domain": ".youtube.com"}
            ... ]
            >>> manager.save_session("device_001", cookies)
            True
        """
        session_path = self._get_session_path(device_id)

        try:
            # Prepare session data with metadata
            session_data = {
                'device_id': device_id,
                'cookies': cookies,
                'saved_at': datetime.now().isoformat(),
                'cookie_count': len(cookies)
            }

            # Serialize to JSON
            json_data = json.dumps(session_data, ensure_ascii=False, indent=2)
            json_bytes = json_data.encode('utf-8')

            # Encrypt
            encrypted_data = self.cipher.encrypt(json_bytes)

            # Write to file
            with open(session_path, 'wb') as f:
                f.write(encrypted_data)

            file_size = session_path.stat().st_size
            self.logger.info(
                f"Session saved successfully | Device: {device_id} | "
                f"Cookies: {len(cookies)} | File: {session_path.name} | "
                f"Size: {file_size} bytes"
            )

            return True

        except Exception as e:
            self.logger.error(
                f"Failed to save session | Device: {device_id} | "
                f"Error: {e.__class__.__name__}: {e}"
            )
            return False

    def load_session(self, device_id: str) -> Optional[List[Dict]]:
        """
        Load cookies from encrypted JSON file.

        Args:
            device_id: Device identifier

        Returns:
            List of cookie dictionaries if successful, None if file missing or corrupted

        Example:
            >>> cookies = manager.load_session("device_001")
            >>> if cookies:
            ...     print(f"Loaded {len(cookies)} cookies")
        """
        session_path = self._get_session_path(device_id)

        # Check if file exists
        if not session_path.exists():
            self.logger.warning(f"Session file not found | Device: {device_id}")
            return None

        try:
            # Read encrypted data
            with open(session_path, 'rb') as f:
                encrypted_data = f.read()

            # Decrypt
            decrypted_bytes = self.cipher.decrypt(encrypted_data)
            json_data = decrypted_bytes.decode('utf-8')

            # Parse JSON
            session_data = json.loads(json_data)

            # Validate structure
            if not isinstance(session_data, dict) or 'cookies' not in session_data:
                raise ValueError("Invalid session data structure")

            cookies = session_data['cookies']
            saved_at = session_data.get('saved_at', 'unknown')

            self.logger.info(
                f"Session loaded successfully | Device: {device_id} | "
                f"Cookies: {len(cookies)} | Saved at: {saved_at}"
            )

            return cookies

        except InvalidToken:
            self.logger.error(
                f"Decryption failed (invalid key or corrupted data) | "
                f"Device: {device_id} | File: {session_path.name}"
            )
            return None

        except json.JSONDecodeError as e:
            self.logger.error(
                f"JSON parsing failed (corrupted data) | "
                f"Device: {device_id} | Error: {e}"
            )
            return None

        except Exception as e:
            self.logger.error(
                f"Failed to load session | Device: {device_id} | "
                f"Error: {e.__class__.__name__}: {e}"
            )
            return None

    def validate_session(self, device_id: str) -> bool:
        """
        Check if session exists and is not corrupted.

        Args:
            device_id: Device identifier

        Returns:
            bool: True if valid session file exists and can be decrypted

        Example:
            >>> if manager.validate_session("device_001"):
            ...     print("Session is valid")
        """
        session_path = self._get_session_path(device_id)

        # File must exist
        if not session_path.exists():
            return False

        # Try to load (will log errors if corrupted)
        cookies = self.load_session(device_id)

        # Valid if we got cookies back
        is_valid = cookies is not None and len(cookies) > 0

        if is_valid:
            self.logger.debug(f"Session validation passed | Device: {device_id}")
        else:
            self.logger.debug(f"Session validation failed | Device: {device_id}")

        return is_valid

    def delete_session(self, device_id: str) -> bool:
        """
        Delete expired or invalid session.

        Args:
            device_id: Device identifier

        Returns:
            bool: True if session deleted, False if not found or error

        Example:
            >>> manager.delete_session("device_001")
            True
        """
        session_path = self._get_session_path(device_id)

        if not session_path.exists():
            self.logger.warning(f"Session file not found for deletion | Device: {device_id}")
            return False

        try:
            session_path.unlink()
            self.logger.info(f"Session deleted | Device: {device_id} | File: {session_path.name}")
            return True

        except Exception as e:
            self.logger.error(
                f"Failed to delete session | Device: {device_id} | "
                f"Error: {e.__class__.__name__}: {e}"
            )
            return False

    def list_sessions(self) -> Dict[str, Dict]:
        """
        List all saved sessions with metadata.

        Returns:
            Dict mapping device_id to session metadata:
            - file_path: Path to session file
            - file_size: Size in bytes
            - created_at: File creation timestamp
            - modified_at: File modification timestamp
            - is_valid: Whether session can be loaded

        Example:
            >>> sessions = manager.list_sessions()
            >>> for device_id, info in sessions.items():
            ...     print(f"{device_id}: {info['file_size']} bytes, valid={info['is_valid']}")
        """
        sessions = {}

        try:
            for session_file in self.sessions_dir.glob('*.json'):
                device_id = session_file.stem
                stat = session_file.stat()

                # Test if session can be loaded
                is_valid = self.validate_session(device_id)

                sessions[device_id] = {
                    'file_path': str(session_file.absolute()),
                    'file_size': stat.st_size,
                    'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                    'modified_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    'is_valid': is_valid
                }

            self.logger.info(f"Listed {len(sessions)} session(s)")

        except Exception as e:
            self.logger.error(f"Failed to list sessions | Error: {e.__class__.__name__}: {e}")

        return sessions

    def cleanup_invalid_sessions(self) -> int:
        """
        Delete all invalid/corrupted session files.

        Returns:
            int: Number of sessions deleted

        Example:
            >>> deleted_count = manager.cleanup_invalid_sessions()
            >>> print(f"Cleaned up {deleted_count} invalid sessions")
        """
        deleted_count = 0

        sessions = self.list_sessions()
        for device_id, info in sessions.items():
            if not info['is_valid']:
                if self.delete_session(device_id):
                    deleted_count += 1

        self.logger.info(f"Cleanup complete | Deleted: {deleted_count} invalid session(s)")
        return deleted_count

    def get_session_metadata(self, device_id: str) -> Optional[Dict]:
        """
        Get metadata for a specific session without loading cookies.

        Args:
            device_id: Device identifier

        Returns:
            Dict with metadata if session exists, None otherwise
        """
        session_path = self._get_session_path(device_id)

        if not session_path.exists():
            return None

        try:
            stat = session_path.stat()
            return {
                'device_id': device_id,
                'file_path': str(session_path.absolute()),
                'file_size': stat.st_size,
                'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'is_valid': self.validate_session(device_id)
            }
        except Exception as e:
            self.logger.error(
                f"Failed to get session metadata | Device: {device_id} | "
                f"Error: {e.__class__.__name__}: {e}"
            )
            return None


# Convenience functions for common operations
def create_session_manager(sessions_dir: str = "sessions") -> SessionManager:
    """
    Factory function to create SessionManager instance.

    Args:
        sessions_dir: Directory for session storage

    Returns:
        Configured SessionManager instance
    """
    return SessionManager(sessions_dir=sessions_dir)


def export_session_to_json(manager: SessionManager, device_id: str, output_path: Path) -> bool:
    """
    Export decrypted session to readable JSON file (for debugging).

    Args:
        manager: SessionManager instance
        device_id: Device identifier
        output_path: Path for output JSON file

    Returns:
        bool: True if export successful

    Warning:
        Exported file will contain unencrypted cookies. Use only for debugging.
    """
    try:
        cookies = manager.load_session(device_id)
        if not cookies:
            return False

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, ensure_ascii=False, indent=2)

        manager.logger.info(f"Session exported | Device: {device_id} | Output: {output_path}")
        return True

    except Exception as e:
        manager.logger.error(f"Export failed | Device: {device_id} | Error: {e}")
        return False


if __name__ == "__main__":
    # Example usage and testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Initialize manager
    manager = SessionManager()

    # Test save/load cycle
    test_cookies = [
        {
            "name": "SID",
            "value": "test_session_id_12345",
            "domain": ".youtube.com",
            "path": "/",
            "secure": True,
            "httpOnly": False
        },
        {
            "name": "HSID",
            "value": "test_hsid_67890",
            "domain": ".youtube.com",
            "path": "/",
            "secure": True,
            "httpOnly": True
        }
    ]

    device_id = "test_device_001"

    print(f"\n=== SessionManager Test ===\n")

    # Save
    print(f"1. Saving session for {device_id}...")
    success = manager.save_session(device_id, test_cookies)
    print(f"   Result: {'SUCCESS' if success else 'FAILED'}")

    # Validate
    print(f"\n2. Validating session...")
    is_valid = manager.validate_session(device_id)
    print(f"   Result: {'VALID' if is_valid else 'INVALID'}")

    # Load
    print(f"\n3. Loading session...")
    loaded_cookies = manager.load_session(device_id)
    if loaded_cookies:
        print(f"   Loaded {len(loaded_cookies)} cookies")
        print(f"   First cookie name: {loaded_cookies[0]['name']}")
    else:
        print(f"   FAILED to load")

    # List all
    print(f"\n4. Listing all sessions...")
    sessions = manager.list_sessions()
    for dev_id, info in sessions.items():
        print(f"   {dev_id}: {info['file_size']} bytes, valid={info['is_valid']}")

    # Metadata
    print(f"\n5. Getting metadata...")
    metadata = manager.get_session_metadata(device_id)
    if metadata:
        print(f"   Created: {metadata['created_at']}")
        print(f"   Modified: {metadata['modified_at']}")
        print(f"   Size: {metadata['file_size']} bytes")

    # Delete
    print(f"\n6. Deleting session...")
    deleted = manager.delete_session(device_id)
    print(f"   Result: {'DELETED' if deleted else 'FAILED'}")

    print(f"\n=== Test Complete ===\n")
