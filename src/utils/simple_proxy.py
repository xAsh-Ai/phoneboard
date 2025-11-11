
import http.server
import socketserver
import urllib.request
from urllib.parse import urlparse

class ProxyHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            # 요청 URL 파싱
            url = self.path
            if not url.startswith('http'):
                url = 'http://' + self.headers.get('Host', '') + url
            
            # 외부 요청
            response = urllib.request.urlopen(url)
            
            # 응답 전송
            self.send_response(200)
            self.send_header('Content-Type', response.headers.get('Content-Type', 'text/html'))
            self.end_headers()
            self.wfile.write(response.read())
            
        except Exception as e:
            self.send_error(500, str(e))

# 프록시 서버 시작
PORT = 8080
with socketserver.TCPServer(("", PORT), ProxyHandler) as httpd:
    print(f"프록시 서버 시작: http://localhost:{PORT}")
    httpd.serve_forever()
