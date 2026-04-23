    #!/usr/bin/env python3
"""
🍺 BEER Token - Web Mining Server
Simple HTTP server to serve the mining web interface
"""

import http.server
import socketserver
import os
import socket
from pathlib import Path

PORT = 8888
SCRIPT_DIR = Path(__file__).parent


def get_local_urls(port: int):
    urls = [f"http://localhost:{port}/beer_web_mining_v2.html"]
    seen = set(urls)

    try:
        hostname = socket.gethostname()
        for family, _, _, _, sockaddr in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip_address = sockaddr[0]
            if ip_address.startswith("127."):
                continue

            url = f"http://{ip_address}:{port}/beer_web_mining_v2.html"
            if url not in seen:
                seen.add(url)
                urls.append(url)
    except OSError:
        pass

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("8.8.8.8", 80))
            ip_address = probe.getsockname()[0]
            if not ip_address.startswith("127."):
                url = f"http://{ip_address}:{port}/beer_web_mining_v2.html"
                if url not in seen:
                    urls.insert(1, url)
                    seen.add(url)
    except OSError:
        pass

    return urls

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SCRIPT_DIR), **kwargs)
    
    def end_headers(self):
        # Add headers to prevent caching
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def log_message(self, format, *args):
        """Custom logging"""
        print(f"[{self.client_address[0]}] {format % args}")

if __name__ == "__main__":
    os.chdir(SCRIPT_DIR)
    
    try:
        with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
            urls = get_local_urls(PORT)
            mobile_urls = "\n".join(f"   - {url}" for url in urls[1:])
            if not mobile_urls:
                mobile_urls = "   - Không phát hiện được IP nội bộ. Kiểm tra Wi-Fi hoặc chạy ipconfig."

            print(f"""
╔════════════════════════════════════════════════════════════╗
║     🍺 BEER TOKEN - WEB MINING SERVER                      ║
╚════════════════════════════════════════════════════════════╝

✅ Mở trên máy tính:
   - {urls[0]}

✅ Mở trên điện thoại cùng Wi-Fi:
{mobile_urls}

📁 Thư mục phục vụ: {SCRIPT_DIR}

🚀 Nhấn Ctrl+C để dừng server

════════════════════════════════════════════════════════════
            """)
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n❌ Server đã dừng")
    except OSError as e:
        print(f"❌ Lỗi: {e}")
        print(f"   Port {PORT} có thể đã bị sử dụng")
        print(f"   Thử thay đổi PORT trong script")
