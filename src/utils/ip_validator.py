"""
IP Validation Module - PhoneBoard Project

Provides comprehensive validation for IP addresses and SOCKS5 proxy connectivity.
Includes format validation, port range checking, and health check functionality.

Author: PhoneBoard Team
Date: 2025-10-31
"""

import re
import socket
import logging
import time
from typing import Tuple

# Configure logging
logger = logging.getLogger(__name__)

# Default configuration
HEALTH_CHECK_CONFIG = {
    "enabled": True,
    "timeout_seconds": 3,
    "retry_count": 2,
    "retry_delay_seconds": 1,
    "parallel_workers": 16,
    "circuit_breaker_threshold": 5
}


class IPValidator:
    """
    Validates IP addresses and SOCKS5 proxy connectivity.
    
    Provides:
    - IPv4 format validation using regex
    - Port range validation (1-65535)
    - SOCKS5 health check with retry logic
    - Circuit breaker pattern for network failures
    """
    
    # IPv4 regex pattern: matches 0-255.0-255.0-255.0-255
    IPV4_PATTERN = re.compile(
        r'^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}'
        r'(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$'
    )
    
    def __init__(self, config: dict = None):
        """
        Initialize validator with configuration.
        
        Args:
            config: Configuration dict with keys:
                - timeout_seconds: Socket timeout (default: 3)
                - retry_count: Number of retries (default: 2)
                - retry_delay_seconds: Delay between retries (default: 1)
                - circuit_breaker_threshold: Consecutive failures before circuit opens (default: 5)
        """
        self.config = config or HEALTH_CHECK_CONFIG
        self.timeout = self.config.get('timeout_seconds', 3)
        self.retry_count = self.config.get('retry_count', 2)
        self.retry_delay = self.config.get('retry_delay_seconds', 1)
        self.circuit_breaker_threshold = self.config.get('circuit_breaker_threshold', 5)
        
        # Circuit breaker state
        self.consecutive_failures = 0
        self.circuit_open = False
        
        logger.debug(f"IPValidator initialized: timeout={self.timeout}s, retries={self.retry_count}")
    
    def validate_ip_format(self, ip: str) -> Tuple[bool, str]:
        """
        Validate IPv4 address format using regex.
        
        Args:
            ip: IP address string to validate
            
        Returns:
            Tuple of (is_valid, error_message)
            - (True, "") if valid
            - (False, error_message) if invalid
            
        Examples:
            >>> validator.validate_ip_format("192.168.1.1")
            (True, "")
            >>> validator.validate_ip_format("256.1.1.1")
            (False, "Invalid IP format: octets must be 0-255")
        """
        if not ip or not isinstance(ip, str):
            return False, "IP address must be a non-empty string"
        
        # Remove whitespace
        ip = ip.strip()
        
        # Check regex pattern
        if not self.IPV4_PATTERN.match(ip):
            return False, f"Invalid IPv4 format: {ip}"
        
        # Additional validation: check octets are 0-255
        try:
            octets = ip.split('.')
            if len(octets) != 4:
                return False, "IPv4 must have exactly 4 octets"
            
            for octet in octets:
                num = int(octet)
                if num < 0 or num > 255:
                    return False, f"Invalid octet value: {num} (must be 0-255)"
        except ValueError as e:
            return False, f"Invalid IP format: {str(e)}"
        
        return True, ""
    
    def validate_port(self, port: int) -> Tuple[bool, str]:
        """
        Validate port number is in valid range.
        
        Args:
            port: Port number to validate
            
        Returns:
            Tuple of (is_valid, error_message)
            
        Examples:
            >>> validator.validate_port(8080)
            (True, "")
            >>> validator.validate_port(0)
            (False, "Port must be in range 1-65535")
            >>> validator.validate_port(70000)
            (False, "Port must be in range 1-65535")
        """
        if not isinstance(port, int):
            try:
                port = int(port)
            except (ValueError, TypeError):
                return False, f"Port must be an integer, got: {type(port).__name__}"
        
        if port < 1 or port > 65535:
            return False, f"Port {port} out of valid range (1-65535)"
        
        return True, ""
    
    def health_check_socks5(self, ip: str, port: int, 
                           username: str = None, password: str = None) -> Tuple[bool, str]:
        """
        Test SOCKS5 proxy connectivity with retry logic.
        
        Performs TCP connection test to verify proxy is reachable.
        Does NOT perform full SOCKS5 handshake (that would be slower).
        
        Args:
            ip: Proxy server IP address
            port: Proxy server port
            username: SOCKS5 username (optional, not used in TCP test)
            password: SOCKS5 password (optional, not used in TCP test)
            
        Returns:
            Tuple of (is_healthy, error_message)
            - (True, "") if connection successful
            - (False, error_message) if connection failed
            
        Note:
            This method implements:
            - Circuit breaker pattern (stops after threshold failures)
            - Retry logic with configurable delay
            - Socket timeout for responsiveness
        """
        # Check circuit breaker
        if self.circuit_open:
            logger.warning(f"Circuit breaker OPEN - skipping health check for {ip}:{port}")
            return False, "Circuit breaker open (too many consecutive failures)"
        
        # Retry loop
        last_error = ""
        for attempt in range(self.retry_count + 1):
            try:
                # Create socket with timeout
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(self.timeout)
                
                # Attempt connection
                logger.debug(f"Health check attempt {attempt + 1}/{self.retry_count + 1}: {ip}:{port}")
                sock.connect((ip, port))
                sock.close()
                
                # Success - reset circuit breaker
                self.consecutive_failures = 0
                self.circuit_open = False
                
                logger.info(f"✓ Health check passed: {ip}:{port}")
                return True, ""
                
            except socket.timeout:
                last_error = f"Connection timeout after {self.timeout}s"
                logger.debug(f"Timeout on attempt {attempt + 1}: {ip}:{port}")
                
            except socket.error as e:
                last_error = f"Socket error: {str(e)}"
                logger.debug(f"Socket error on attempt {attempt + 1}: {ip}:{port} - {e}")
                
            except Exception as e:
                last_error = f"Unexpected error: {str(e)}"
                logger.error(f"Unexpected error during health check: {ip}:{port} - {e}")
            
            # Delay before retry (except on last attempt)
            if attempt < self.retry_count:
                time.sleep(self.retry_delay)
        
        # All retries failed
        self.consecutive_failures += 1
        
        # Check if circuit breaker should open
        if self.consecutive_failures >= self.circuit_breaker_threshold:
            self.circuit_open = True
            logger.error(
                f"Circuit breaker OPENED after {self.consecutive_failures} consecutive failures"
            )
        
        logger.warning(
            f"✗ Health check failed for {ip}:{port} after {self.retry_count + 1} attempts: {last_error}"
        )
        return False, last_error
    
    def reset_circuit_breaker(self):
        """
        Manually reset circuit breaker state.
        
        Useful for:
        - After fixing network issues
        - When resuming validation after pause
        - Testing purposes
        """
        self.consecutive_failures = 0
        self.circuit_open = False
        logger.info("Circuit breaker manually reset")
    
    def get_stats(self) -> dict:
        """
        Get current validator statistics.
        
        Returns:
            Dict with keys:
            - consecutive_failures: Current failure count
            - circuit_open: Whether circuit breaker is open
            - timeout: Configured timeout
            - retry_count: Configured retry count
        """
        return {
            "consecutive_failures": self.consecutive_failures,
            "circuit_open": self.circuit_open,
            "timeout_seconds": self.timeout,
            "retry_count": self.retry_count,
            "circuit_breaker_threshold": self.circuit_breaker_threshold
        }


# Convenience function for quick validation
def validate_proxy(ip: str, port: int, username: str = None, password: str = None,
                  config: dict = None) -> Tuple[bool, str, dict]:
    """
    Convenience function to validate a proxy with all checks.
    
    Args:
        ip: Proxy IP address
        port: Proxy port
        username: SOCKS5 username (optional)
        password: SOCKS5 password (optional)
        config: Validation configuration (optional)
        
    Returns:
        Tuple of (is_valid, error_message, validation_details)
        
    Example:
        >>> is_valid, error, details = validate_proxy("192.168.1.1", 1080)
        >>> if is_valid:
        >>>     print("Proxy is valid and healthy!")
        >>> else:
        >>>     print(f"Validation failed: {error}")
    """
    validator = IPValidator(config)
    
    # Step 1: Validate IP format
    ip_valid, ip_error = validator.validate_ip_format(ip)
    if not ip_valid:
        return False, ip_error, {
            "ip_format_valid": False,
            "port_valid": False,
            "health_check_passed": False,
            "error": ip_error
        }
    
    # Step 2: Validate port
    port_valid, port_error = validator.validate_port(port)
    if not port_valid:
        return False, port_error, {
            "ip_format_valid": True,
            "port_valid": False,
            "health_check_passed": False,
            "error": port_error
        }
    
    # Step 3: Health check
    if config and not config.get('enabled', True):
        # Health checks disabled
        return True, "", {
            "ip_format_valid": True,
            "port_valid": True,
            "health_check_passed": None,
            "error": None
        }
    
    health_ok, health_error = validator.health_check_socks5(ip, port, username, password)
    
    return health_ok, health_error, {
        "ip_format_valid": True,
        "port_valid": True,
        "health_check_passed": health_ok,
        "error": health_error if not health_ok else None
    }


if __name__ == "__main__":
    # Example usage and testing
    print("IPValidator - Example Usage")
    print("=" * 60)
    
    validator = IPValidator()
    
    # Test 1: Valid IP format
    print("\n[Test 1] Valid IP format:")
    is_valid, error = validator.validate_ip_format("192.168.1.1")
    print(f"  192.168.1.1 -> Valid: {is_valid}, Error: {error}")
    
    # Test 2: Invalid IP format
    print("\n[Test 2] Invalid IP format:")
    is_valid, error = validator.validate_ip_format("256.1.1.1")
    print(f"  256.1.1.1 -> Valid: {is_valid}, Error: {error}")
    
    # Test 3: Valid port
    print("\n[Test 3] Valid port:")
    is_valid, error = validator.validate_port(8080)
    print(f"  8080 -> Valid: {is_valid}, Error: {error}")
    
    # Test 4: Invalid port
    print("\n[Test 4] Invalid port:")
    is_valid, error = validator.validate_port(70000)
    print(f"  70000 -> Valid: {is_valid}, Error: {error}")
    
    # Test 5: Health check (will fail for non-existent proxy)
    print("\n[Test 5] Health check (example - will likely fail):")
    is_healthy, error = validator.health_check_socks5("192.168.1.100", 1080)
    print(f"  192.168.1.100:1080 -> Healthy: {is_healthy}, Error: {error}")
    
    # Test 6: Get validator stats
    print("\n[Test 6] Validator statistics:")
    stats = validator.get_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n" + "=" * 60)
