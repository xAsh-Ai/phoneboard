"""
Comprehensive test suite for SessionManager

Tests all functionality including:
- Session save/load/delete cycle
- Encryption/decryption
- Error handling
- Validation
- Metadata operations
- Edge cases
"""

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from src.youtube.session_manager import (
    SessionManager,
    SessionEncryptionError,
    SessionStorageError,
    create_session_manager,
    export_session_to_json
)


@pytest.fixture
def temp_sessions_dir():
    """Create temporary sessions directory for testing"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def session_manager(temp_sessions_dir):
    """Create SessionManager instance with temporary directory"""
    return SessionManager(sessions_dir=temp_sessions_dir)


@pytest.fixture
def sample_cookies():
    """Sample cookie data for testing"""
    return [
        {
            "name": "SID",
            "value": "test_session_id_abc123",
            "domain": ".youtube.com",
            "path": "/",
            "secure": True,
            "httpOnly": False,
            "sameSite": "None"
        },
        {
            "name": "HSID",
            "value": "test_hsid_xyz789",
            "domain": ".youtube.com",
            "path": "/",
            "secure": True,
            "httpOnly": True,
            "sameSite": "Lax"
        },
        {
            "name": "__Secure-3PSID",
            "value": "test_secure_psid_def456",
            "domain": ".youtube.com",
            "path": "/",
            "secure": True,
            "httpOnly": True,
            "sameSite": "None"
        }
    ]


class TestSessionManagerInitialization:
    """Tests for SessionManager initialization"""

    def test_init_creates_sessions_directory(self, temp_sessions_dir):
        """Test that initialization creates sessions directory"""
        manager = SessionManager(sessions_dir=temp_sessions_dir)
        assert Path(temp_sessions_dir).exists()
        assert Path(temp_sessions_dir).is_dir()

    def test_init_with_nonexistent_directory(self):
        """Test initialization with non-existent directory path"""
        with tempfile.TemporaryDirectory() as tmpdir:
            sessions_path = Path(tmpdir) / "nested" / "sessions"
            manager = SessionManager(sessions_dir=str(sessions_path))
            assert sessions_path.exists()

    def test_init_generates_encryption_key(self, session_manager):
        """Test that encryption key is generated"""
        assert session_manager.encryption_key is not None
        assert session_manager.cipher is not None

    def test_init_loads_key_from_environment(self, temp_sessions_dir):
        """Test loading encryption key from environment variable"""
        from cryptography.fernet import Fernet
        test_key = Fernet.generate_key()

        with patch.dict(os.environ, {'PHONEBOARD_SESSION_KEY': test_key.decode('utf-8')}):
            manager = SessionManager(sessions_dir=temp_sessions_dir)
            assert manager.encryption_key == test_key


class TestSessionSaveLoad:
    """Tests for save and load operations"""

    def test_save_session_success(self, session_manager, sample_cookies):
        """Test successful session save"""
        result = session_manager.save_session("device_001", sample_cookies)
        assert result is True

    def test_save_creates_encrypted_file(self, session_manager, sample_cookies):
        """Test that save creates encrypted file"""
        device_id = "device_001"
        session_manager.save_session(device_id, sample_cookies)

        session_path = session_manager._get_session_path(device_id)
        assert session_path.exists()

        # Verify file is encrypted (not readable as plain JSON)
        with open(session_path, 'rb') as f:
            content = f.read()

        with pytest.raises(json.JSONDecodeError):
            json.loads(content)

    def test_load_session_success(self, session_manager, sample_cookies):
        """Test successful session load"""
        device_id = "device_001"
        session_manager.save_session(device_id, sample_cookies)

        loaded = session_manager.load_session(device_id)
        assert loaded is not None
        assert len(loaded) == len(sample_cookies)
        assert loaded[0]['name'] == sample_cookies[0]['name']
        assert loaded[0]['value'] == sample_cookies[0]['value']

    def test_load_nonexistent_session(self, session_manager):
        """Test loading non-existent session returns None"""
        loaded = session_manager.load_session("nonexistent_device")
        assert loaded is None

    def test_save_load_cycle_preserves_data(self, session_manager, sample_cookies):
        """Test that save/load cycle preserves all cookie data"""
        device_id = "device_001"
        session_manager.save_session(device_id, sample_cookies)
        loaded = session_manager.load_session(device_id)

        assert loaded == sample_cookies

    def test_save_empty_cookies_list(self, session_manager):
        """Test saving empty cookies list"""
        result = session_manager.save_session("device_001", [])
        assert result is True

        loaded = session_manager.load_session("device_001")
        assert loaded == []

    def test_save_with_unicode_characters(self, session_manager):
        """Test saving cookies with unicode characters"""
        cookies = [
            {
                "name": "test_cookie",
                "value": "한글_테스트_日本語_中文",
                "domain": ".youtube.com"
            }
        ]

        device_id = "device_unicode"
        session_manager.save_session(device_id, cookies)
        loaded = session_manager.load_session(device_id)

        assert loaded[0]['value'] == cookies[0]['value']


class TestSessionValidation:
    """Tests for session validation"""

    def test_validate_existing_valid_session(self, session_manager, sample_cookies):
        """Test validation of valid session"""
        device_id = "device_001"
        session_manager.save_session(device_id, sample_cookies)

        is_valid = session_manager.validate_session(device_id)
        assert is_valid is True

    def test_validate_nonexistent_session(self, session_manager):
        """Test validation of non-existent session"""
        is_valid = session_manager.validate_session("nonexistent_device")
        assert is_valid is False

    def test_validate_empty_session(self, session_manager):
        """Test validation of session with empty cookies"""
        device_id = "device_empty"
        session_manager.save_session(device_id, [])

        is_valid = session_manager.validate_session(device_id)
        assert is_valid is False  # Empty cookies = invalid

    def test_validate_corrupted_session(self, session_manager, sample_cookies):
        """Test validation of corrupted session file"""
        device_id = "device_corrupted"
        session_manager.save_session(device_id, sample_cookies)

        # Corrupt the file
        session_path = session_manager._get_session_path(device_id)
        with open(session_path, 'wb') as f:
            f.write(b"corrupted data")

        is_valid = session_manager.validate_session(device_id)
        assert is_valid is False


class TestSessionDeletion:
    """Tests for session deletion"""

    def test_delete_existing_session(self, session_manager, sample_cookies):
        """Test deletion of existing session"""
        device_id = "device_001"
        session_manager.save_session(device_id, sample_cookies)

        result = session_manager.delete_session(device_id)
        assert result is True

        # Verify file is gone
        session_path = session_manager._get_session_path(device_id)
        assert not session_path.exists()

    def test_delete_nonexistent_session(self, session_manager):
        """Test deletion of non-existent session"""
        result = session_manager.delete_session("nonexistent_device")
        assert result is False


class TestSessionListing:
    """Tests for session listing and metadata"""

    def test_list_empty_sessions(self, session_manager):
        """Test listing when no sessions exist"""
        sessions = session_manager.list_sessions()
        assert sessions == {}

    def test_list_multiple_sessions(self, session_manager, sample_cookies):
        """Test listing multiple sessions"""
        devices = ["device_001", "device_002", "device_003"]

        for device_id in devices:
            session_manager.save_session(device_id, sample_cookies)

        sessions = session_manager.list_sessions()
        assert len(sessions) == 3

        for device_id in devices:
            assert device_id in sessions
            assert sessions[device_id]['is_valid'] is True
            assert sessions[device_id]['file_size'] > 0

    def test_get_session_metadata(self, session_manager, sample_cookies):
        """Test getting metadata for specific session"""
        device_id = "device_001"
        session_manager.save_session(device_id, sample_cookies)

        metadata = session_manager.get_session_metadata(device_id)
        assert metadata is not None
        assert metadata['device_id'] == device_id
        assert metadata['file_size'] > 0
        assert 'created_at' in metadata
        assert 'modified_at' in metadata
        assert metadata['is_valid'] is True

    def test_get_metadata_nonexistent_session(self, session_manager):
        """Test getting metadata for non-existent session"""
        metadata = session_manager.get_session_metadata("nonexistent_device")
        assert metadata is None


class TestSessionCleanup:
    """Tests for cleanup operations"""

    def test_cleanup_invalid_sessions(self, session_manager, sample_cookies):
        """Test cleanup of invalid sessions"""
        # Create valid sessions
        session_manager.save_session("device_valid_1", sample_cookies)
        session_manager.save_session("device_valid_2", sample_cookies)

        # Create corrupted sessions
        for device_id in ["device_corrupt_1", "device_corrupt_2"]:
            session_path = session_manager._get_session_path(device_id)
            with open(session_path, 'wb') as f:
                f.write(b"corrupted data")

        # Run cleanup
        deleted_count = session_manager.cleanup_invalid_sessions()
        assert deleted_count == 2

        # Verify valid sessions remain
        sessions = session_manager.list_sessions()
        assert len(sessions) == 2
        assert "device_valid_1" in sessions
        assert "device_valid_2" in sessions


class TestEdgeCases:
    """Tests for edge cases and error handling"""

    def test_device_id_sanitization(self, session_manager, sample_cookies):
        """Test that device IDs are sanitized to prevent path traversal"""
        dangerous_id = "../../../etc/passwd"
        session_manager.save_session(dangerous_id, sample_cookies)

        # Should create safe filename
        session_path = session_manager._get_session_path(dangerous_id)
        assert ".." not in str(session_path)
        assert "passwd" in str(session_path)  # Sanitized version

    def test_large_cookie_data(self, session_manager):
        """Test handling of large cookie values"""
        large_cookies = [
            {
                "name": "large_cookie",
                "value": "X" * 10000,  # 10KB value
                "domain": ".youtube.com"
            }
        ]

        device_id = "device_large"
        result = session_manager.save_session(device_id, large_cookies)
        assert result is True

        loaded = session_manager.load_session(device_id)
        assert loaded[0]['value'] == large_cookies[0]['value']

    def test_many_cookies(self, session_manager):
        """Test handling many cookies"""
        many_cookies = [
            {
                "name": f"cookie_{i}",
                "value": f"value_{i}",
                "domain": ".youtube.com"
            }
            for i in range(100)
        ]

        device_id = "device_many"
        result = session_manager.save_session(device_id, many_cookies)
        assert result is True

        loaded = session_manager.load_session(device_id)
        assert len(loaded) == 100

    def test_concurrent_access(self, session_manager, sample_cookies):
        """Test basic concurrent access (multiple saves)"""
        device_id = "device_001"

        # Multiple saves should work
        for i in range(5):
            cookies = sample_cookies.copy()
            cookies[0]['value'] = f"value_{i}"
            result = session_manager.save_session(device_id, cookies)
            assert result is True

        # Should have latest value
        loaded = session_manager.load_session(device_id)
        assert loaded[0]['value'] == "value_4"


class TestFactoryFunctions:
    """Tests for convenience factory functions"""

    def test_create_session_manager(self, temp_sessions_dir):
        """Test factory function creates valid manager"""
        manager = create_session_manager(sessions_dir=temp_sessions_dir)
        assert isinstance(manager, SessionManager)
        assert manager.sessions_dir == Path(temp_sessions_dir)

    def test_export_session_to_json(self, session_manager, sample_cookies):
        """Test exporting session to JSON file"""
        device_id = "device_001"
        session_manager.save_session(device_id, sample_cookies)

        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            output_path = Path(f.name)

        try:
            result = export_session_to_json(session_manager, device_id, output_path)
            assert result is True
            assert output_path.exists()

            # Verify exported JSON
            with open(output_path, 'r') as f:
                exported = json.load(f)
            assert exported == sample_cookies
        finally:
            output_path.unlink()


class TestErrorHandling:
    """Tests for error handling"""

    def test_load_with_wrong_encryption_key(self, temp_sessions_dir, sample_cookies):
        """Test loading session with wrong encryption key fails gracefully"""
        # Save with one key
        manager1 = SessionManager(sessions_dir=temp_sessions_dir)
        manager1.save_session("device_001", sample_cookies)

        # Try to load with different key
        from cryptography.fernet import Fernet
        manager2 = SessionManager(sessions_dir=temp_sessions_dir)
        manager2.encryption_key = Fernet.generate_key()
        manager2.cipher = Fernet(manager2.encryption_key)

        loaded = manager2.load_session("device_001")
        assert loaded is None  # Should fail gracefully

    def test_invalid_json_structure(self, session_manager):
        """Test handling of invalid JSON structure"""
        device_id = "device_invalid"
        session_path = session_manager._get_session_path(device_id)

        # Create file with valid encryption but invalid structure
        invalid_data = json.dumps({"wrong": "structure"})
        encrypted = session_manager.cipher.encrypt(invalid_data.encode('utf-8'))

        with open(session_path, 'wb') as f:
            f.write(encrypted)

        loaded = session_manager.load_session(device_id)
        assert loaded is None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
