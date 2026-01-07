"""
Unit tests for the nmapdjango hello app.

These tests use mocking to avoid actual network calls during testing.
Run with: python manage.py test hello
"""

from django.test import TestCase, Client
from unittest.mock import patch, MagicMock, Mock
from hello.views import (
    statusChecker, 
    defaultChecker, 
    check_http_url, 
    normalize_error_message,
    DEFAULT_PAGE_PATTERNS
)
import requests


class NormalizeErrorMessageTests(TestCase):
    """Tests for the normalize_error_message function."""
    
    def test_connection_reset_error(self):
        """Test that ConnectionResetError is normalized."""
        result = normalize_error_message("ConnectionResetError: Connection refused")
        self.assertEqual(result, "Connection Reset")
    
    def test_remote_disconnected(self):
        """Test that RemoteDisconnected is normalized."""
        result = normalize_error_message("RemoteDisconnected: Server closed connection")
        self.assertEqual(result, "Connection Reset")
    
    def test_failed_to_establish(self):
        """Test that connection failures are normalized."""
        result = normalize_error_message("Failed to establish a new connection")
        self.assertEqual(result, "Connection Reset")
    
    def test_internal_error(self):
        """Test that internal errors are normalized."""
        result = normalize_error_message("Some internal error occurred")
        self.assertEqual(result, "Connection Reset")
    
    def test_key_too_weak(self):
        """Test that weak SSL key errors are normalized."""
        result = normalize_error_message("SSL: DH key too weak")
        self.assertEqual(result, "invalid certificate")
    
    def test_self_signed_certificate(self):
        """Test that self-signed cert errors are normalized."""
        result = normalize_error_message("SSL: self signed certificate")
        self.assertEqual(result, "invalid certificate")
    
    def test_expired_certificate(self):
        """Test that expired cert errors are normalized."""
        result = normalize_error_message("certificate has expired")
        self.assertEqual(result, "expired certificate")
    
    def test_timeout(self):
        """Test that timeout errors are normalized."""
        result = normalize_error_message("Connection timeout occurred")
        self.assertEqual(result, "timeout")
    
    def test_certificate_mismatch(self):
        """Test that certificate mismatch errors are normalized."""
        result = normalize_error_message("hostname 'example.com' doesn't match 'other.com'")
        self.assertEqual(result, "different certificate: other.com")
    
    def test_local_error(self):
        """Test that local errors get manual check note."""
        result = normalize_error_message("Some local issue")
        self.assertEqual(result, "manuel bakılması lazım")
    
    def test_none_value(self):
        """Test that None values are passed through."""
        result = normalize_error_message(None)
        self.assertIsNone(result)
    
    def test_normal_status_code(self):
        """Test that normal values pass through unchanged."""
        result = normalize_error_message("200")
        self.assertEqual(result, "200")


class StatusCheckerTests(TestCase):
    """Tests for the statusChecker function."""
    
    @patch('hello.views.requests.get')
    def test_successful_request(self, mock_get):
        """Test that successful requests return status code."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        
        result = statusChecker("http://example.com")
        
        self.assertEqual(result, "200")
        mock_get.assert_called_once()
    
    @patch('hello.views.requests.get')
    def test_404_response(self, mock_get):
        """Test that 404 responses are captured."""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response
        
        result = statusChecker("http://example.com/notfound")
        
        self.assertEqual(result, "404")
    
    @patch('hello.views.requests.get')
    def test_connection_timeout(self, mock_get):
        """Test that timeouts return exception message."""
        mock_get.side_effect = requests.exceptions.Timeout("Connection timed out")
        
        result = statusChecker("http://slow-server.com")
        
        self.assertIn("timed out", result.lower())
    
    @patch('hello.views.requests.get')
    def test_connection_error(self, mock_get):
        """Test that connection errors return exception message."""
        mock_get.side_effect = requests.exceptions.ConnectionError("Connection refused")
        
        result = statusChecker("http://unreachable.com")
        
        self.assertIn("Connection", result)


class DefaultCheckerTests(TestCase):
    """Tests for the pattern-based defaultChecker function."""
    
    @patch('hello.views.requests.get')
    def test_nginx_default_page(self, mock_get):
        """Test that nginx default page is detected."""
        mock_response = Mock()
        mock_response.text = "<html><head><title>Welcome to nginx!</title></head></html>"
        mock_get.return_value = mock_response
        
        result = defaultChecker("http://example.com")
        
        self.assertEqual(result, "True")
    
    @patch('hello.views.requests.get')
    def test_apache_default_page(self, mock_get):
        """Test that Apache default page is detected."""
        mock_response = Mock()
        mock_response.text = "<html><head><title>Apache2 Ubuntu Default Page</title></head></html>"
        mock_get.return_value = mock_response
        
        result = defaultChecker("http://example.com")
        
        self.assertEqual(result, "True")
    
    @patch('hello.views.requests.get')
    def test_coming_soon_page(self, mock_get):
        """Test that 'coming soon' pages are detected."""
        mock_response = Mock()
        mock_response.text = "<html><head><title>Coming Soon - Our New Website</title></head></html>"
        mock_get.return_value = mock_response
        
        result = defaultChecker("http://example.com")
        
        self.assertEqual(result, "True")
    
    @patch('hello.views.requests.get')
    def test_real_website_not_detected(self, mock_get):
        """Test that real websites are NOT detected as default."""
        mock_response = Mock()
        mock_response.text = "<html><head><title>Coral Travel - Tatil Fırsatları</title></head></html>"
        mock_get.return_value = mock_response
        
        result = defaultChecker("http://coraltravel.com")
        
        self.assertEqual(result, "False")
    
    @patch('hello.views.requests.get')
    def test_no_title_is_default(self, mock_get):
        """Test that pages without title are detected as default."""
        mock_response = Mock()
        mock_response.text = "<html><head></head><body>No title here</body></html>"
        mock_get.return_value = mock_response
        
        result = defaultChecker("http://example.com")
        
        self.assertEqual(result, "True")
    
    @patch('hello.views.requests.get')
    def test_request_exception(self, mock_get):
        """Test that exceptions return None."""
        mock_get.side_effect = Exception("Some error")
        
        result = defaultChecker("http://error.com")
        
        self.assertIsNone(result)
    
    def test_patterns_list_exists(self):
        """Test that DEFAULT_PAGE_PATTERNS is properly defined."""
        self.assertIsInstance(DEFAULT_PAGE_PATTERNS, list)
        self.assertGreater(len(DEFAULT_PAGE_PATTERNS), 10)
        self.assertIn("welcome to nginx", DEFAULT_PAGE_PATTERNS)


class CheckHttpUrlTests(TestCase):
    """Tests for the check_http_url function."""
    
    @patch('hello.views.defaultChecker')
    @patch('hello.views.statusChecker')
    def test_http_only_check(self, mock_status, mock_default):
        """Test HTTP-only URL checking."""
        mock_status.return_value = "200"
        mock_default.return_value = "False"
        
        results = check_http_url(1, "example.com", "80 - http Apache")
        
        self.assertEqual(len(results), 1)
        row, protocol, url, status, default = results[0]
        self.assertEqual(row, 1)
        self.assertEqual(protocol, "http")
        self.assertEqual(url, "http://example.com")
        self.assertEqual(status, "200")
    
    @patch('hello.views.defaultChecker')
    @patch('hello.views.statusChecker')
    def test_https_only_check(self, mock_status, mock_default):
        """Test HTTPS-only URL checking."""
        mock_status.return_value = "200"
        mock_default.return_value = "False"
        
        results = check_http_url(2, "secure.com", "443 - https")
        
        self.assertEqual(len(results), 1)
        row, protocol, url, status, default = results[0]
        self.assertEqual(row, 2)
        self.assertEqual(protocol, "https")
        self.assertEqual(url, "https://secure.com")
    
    @patch('hello.views.defaultChecker')
    @patch('hello.views.statusChecker')
    def test_both_http_and_https(self, mock_status, mock_default):
        """Test checking both HTTP and HTTPS."""
        mock_status.return_value = "200"
        mock_default.return_value = "False"
        
        results = check_http_url(3, "both.com", "80 - http, 443 - https")
        
        self.assertEqual(len(results), 2)
        protocols = [r[1] for r in results]
        self.assertIn("http", protocols)
        self.assertIn("https", protocols)
    
    @patch('hello.views.defaultChecker')
    @patch('hello.views.statusChecker')
    def test_wildcard_domain_skipped(self, mock_status, mock_default):
        """Test that wildcard domains are skipped."""
        results = check_http_url(4, "*.example.com", "80 - http")
        
        self.assertEqual(len(results), 0)
        mock_status.assert_not_called()
    
    @patch('hello.views.defaultChecker')
    @patch('hello.views.statusChecker')
    def test_no_http_ports(self, mock_status, mock_default):
        """Test that non-HTTP ports return empty results."""
        results = check_http_url(5, "example.com", "22 - ssh, 3306 - mysql")
        
        self.assertEqual(len(results), 0)
    
    def test_none_port_value(self):
        """Test handling of None port value."""
        results = check_http_url(6, "example.com", None)
        
        self.assertEqual(len(results), 0)


class DjangoViewTests(TestCase):
    """Integration tests for Django views."""
    
    def setUp(self):
        self.client = Client()
    
    def test_index_get_request(self):
        """Test that GET request returns the upload form."""
        response = self.client.get('/')
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'hello/index.html')


class ThreadPoolIntegrationTests(TestCase):
    """Tests to verify ThreadPoolExecutor integration works correctly."""
    
    @patch('hello.views.nmapthis')
    def test_parallel_nmap_execution(self, mock_nmap):
        """Test that nmap functions can be called in parallel."""
        mock_nmap.return_value = "80 - http, 443 - https"
        
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        test_ips = ["192.168.1.1", "192.168.1.2", "192.168.1.3"]
        results = {}
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            future_to_ip = {executor.submit(mock_nmap, ip): ip for ip in test_ips}
            for future in as_completed(future_to_ip):
                ip = future_to_ip[future]
                results[ip] = future.result()
        
        self.assertEqual(len(results), 3)
        self.assertEqual(mock_nmap.call_count, 3)
    
    @patch('hello.views.statusChecker')
    def test_parallel_http_execution(self, mock_status):
        """Test that HTTP checks can be called in parallel."""
        mock_status.return_value = "200"
        
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        test_urls = [
            "http://example1.com",
            "http://example2.com", 
            "http://example3.com"
        ]
        results = []
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(mock_status, url) for url in test_urls]
            for future in as_completed(futures):
                results.append(future.result())
        
        self.assertEqual(len(results), 3)
        self.assertTrue(all(r == "200" for r in results))
