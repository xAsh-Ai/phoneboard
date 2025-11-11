"""
IP Loader Module - PhoneBoard Project

Robust loading of proxy list from ip.txt with retry logic and comment handling.
Handles OneDrive file locks, UTF-8-sig encoding, and malformed lines gracefully.

Author: PhoneBoard Team
Date: 2025-10-31
"""

import re
import time
import logging
from pathlib import Path
from typing import List, Dict, Optional

# Configure logging
logger = logging.getLogger(__name__)

# Default configuration
IP_LOADER_CONFIG = {
    "encoding": "utf-8-sig",  # Handles Excel-exported CSV with BOM
    "retry_attempts": 3,
    "retry_base_delay": 0.1,  # Exponential: 0.1s, 0.2s, 0.4s
    "comment_patterns": [r"^#", r"^\s*ip\s+port"],
    "allow_blank_lines": True
}


class IPLoader:
    """
    Loads proxy list from ip.txt with retry logic and validation.
    
    Features:
    - UTF-8-sig encoding (handles Excel BOM)
    - Exponential backoff retry for file locks
    - Comment line detection (# prefix or ip/port headers)
    - Blank line skipping
    - Tab/space-separated parsing
    - Detailed error reporting
    """
    
    def __init__(self, file_path: str, config: dict = None):
        """
        Initialize IP loader.
        
        Args:
            file_path: Path to ip.txt file
            config: Configuration dict (uses IP_LOADER_CONFIG defaults)
        """
        self.file_path = Path(file_path)
        self.config = config or IP_LOADER_CONFIG
        
        self.encoding = self.config.get('encoding', 'utf-8-sig')
        self.retry_attempts = self.config.get('retry_attempts', 3)
        self.retry_base_delay = self.config.get('retry_base_delay', 0.1)
        self.comment_patterns = self.config.get('comment_patterns', [])
        self.allow_blank_lines = self.config.get('allow_blank_lines', True)
        
        # Compile regex patterns
        self.compiled_patterns = [re.compile(p, re.IGNORECASE) for p in self.comment_patterns]
        
        logger.debug(
            f"IPLoader initialized: file={self.file_path}, "
f"encoding={self.encoding}, retries={self.retry_attempts}"
        )
    
    def _is_comment_line(self, line: str) -> bool:
        """
        Check if line is a comment or header.
        
        Args:
            line: Line to check
            
        Returns:
            True if line should be skipped (comment/header)
        """
        line = line.strip()
        
        # Blank line
        if not line and self.allow_blank_lines:
            return True
        
        # Check against comment patterns
        for pattern in self.compiled_patterns:
            if pattern.match(line):
                return True
        
        return False
    
    def _parse_line(self, line: str, line_num: int) -> Optional[Dict[str, any]]:
        """
        Parse single line into proxy dictionary.
        
        Expected format:
            ip    port    username    password
        
        Separators: tabs or multiple spaces
        
        Args:
            line: Line to parse
            line_num: Line number (for error reporting)
            
        Returns:
            Dict with keys: ip, port, username, password
            None if line cannot be parsed
        """
        # Split by whitespace (handles tabs and spaces)
        parts = re.split(r'\s+', line.strip())
        parts = [p for p in parts if p]  # Remove empty strings
        
        if len(parts) < 2:
            logger.warning(f"Line {line_num}: Not enough columns (need at least ip, port)")
            return None
        
        try:
            proxy_dict = {
                'ip': parts[0],
                'port': int(parts[1]),
                'username': parts[2] if len(parts) > 2 else None,
                'password': parts[3] if len(parts) > 3 else None
            }
            
            logger.debug(f"Line {line_num}: Parsed {proxy_dict['ip']}:{proxy_dict['port']}")
            return proxy_dict
            
        except ValueError as e:
            logger.error(f"Line {line_num}: Invalid port number '{parts[1]}': {e}")
            return None
        except Exception as e:
            logger.error(f"Line {line_num}: Unexpected parse error: {e}")
            return None
    
    def load_proxies(self) -> List[Dict[str, any]]:
        """
        Load and parse ip.txt with retry logic.
        
        Returns:
            List of proxy dicts, each with keys: ip, port, username, password
            
        Raises:
            FileNotFoundError: If ip.txt doesn't exist after all retries
            PermissionError: If file cannot be read due to permissions
        """
        # Check file exists
        if not self.file_path.exists():
            raise FileNotFoundError(f"IP file not found: {self.file_path}")
        
        # Retry loop for file locks
        last_error = None
        for attempt in range(self.retry_attempts):
            try:
                # Calculate exponential backoff delay
                if attempt > 0:
                    delay = self.retry_base_delay * (2 ** (attempt - 1))
                    logger.debug(f"Retry attempt {attempt + 1}/{self.retry_attempts} after {delay}s delay")
                    time.sleep(delay)
                
                # Read file with UTF-8-sig encoding
                logger.info(f"Loading proxies from: {self.file_path}")
                with open(self.file_path, 'r', encoding=self.encoding) as f:
                    lines = f.readlines()
                
                # Parse lines
                proxies = []
                for i, line in enumerate(lines, 1):
                    # Skip comments and blank lines
                    if self._is_comment_line(line):
                        logger.debug(f"Line {i}: Skipped (comment/blank)")
                        continue
                    
                    # Parse line
                    proxy_dict = self._parse_line(line, i)
                    if proxy_dict:
                        proxies.append(proxy_dict)
                
                logger.info(f"Successfully loaded {len(proxies)} proxies from {len(lines)} lines")
                return proxies
                
            except PermissionError as e:
                last_error = e
                logger.warning(
                    f"File lock detected on attempt {attempt + 1}/{self.retry_attempts}: {e}"
                )
                
            except OSError as e:
                last_error = e
                logger.warning(
                    f"OS error on attempt {attempt + 1}/{self.retry_attempts}: {e}"
                )
                
            except Exception as e:
                # Unexpected error - don't retry
                logger.error(f"Unexpected error loading proxies: {e}")
                raise
        
        # All retries failed
        logger.error(
            f"Failed to load proxies after {self.retry_attempts} attempts. "
            f"Last error: {last_error}"
        )
        raise PermissionError(
            f"Cannot read {self.file_path} (OneDrive file lock?). "
            f"Tried {self.retry_attempts} times."
        )
    
    def get_stats(self) -> dict:
        """
        Get loader configuration statistics.
        
        Returns:
            Dict with configuration details
        """
        return {
            "file_path": str(self.file_path),
            "file_exists": self.file_path.exists(),
            "encoding": self.encoding,
            "retry_attempts": self.retry_attempts,
            "retry_base_delay": self.retry_base_delay,
            "comment_patterns": self.comment_patterns
        }


if __name__ == "__main__":
    # Example usage and testing
    import sys
    
    print("IPLoader - Example Usage")
    print("=" * 60)
    
    # Use actual ip.txt file
    ip_file = Path("ip.txt")
    
    if not ip_file.exists():
        print(f"\n[ERROR] ip.txt not found in current directory")
        print("Creating sample ip.txt for testing...")
        
        # Create sample file
        with open(ip_file, 'w', encoding='utf-8-sig') as f:
            f.write("# Sample proxy list\n")
            f.write("ip\t\tport\tid\t\tpw\n")
            f.write("\n")
            f.write("211.254.24.43\t4020\tnicegolf\t1234\n")
            f.write("211.254.24.120\t4043\tnicegolf\t1234\n")
            f.write("192.168.1.1\t1080\tuser\tpass\n")
        
        print(f"Created sample {ip_file}")
    
    # Test loader
    print(f"\n[Test 1] Load proxies from {ip_file}:")
    loader = IPLoader(str(ip_file))
    
    try:
        proxies = loader.load_proxies()
        print(f"  Loaded {len(proxies)} proxies:")
        for i, proxy in enumerate(proxies, 1):
            auth = f" (auth: {proxy['username']})" if proxy['username'] else ""
            print(f"    {i}. {proxy['ip']}:{proxy['port']}{auth}")
    
    except Exception as e:
        print(f"  ERROR: {e}")
    
    # Test stats
    print(f"\n[Test 2] Loader statistics:")
    stats = loader.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Test with non-existent file
    print(f"\n[Test 3] Load from non-existent file:")
    bad_loader = IPLoader("nonexistent.txt")
    try:
        proxies = bad_loader.load_proxies()
    except FileNotFoundError as e:
        print(f"  Expected error: {e}")
    
    print("\n" + "=" * 60)
