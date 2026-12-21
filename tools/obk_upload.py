#!/usr/bin/env python3
"""Upload a file to the OpenBeken LittleFS in ONE TCP segment (headers + body).
The OpenBeken RTL87X0C HTTP server only reads the first recv: with curl, the body
arrives in a second packet and the file can be saved empty or truncated.
Usage: obk_upload.py IP local_file [remote_name]; checks the result by reading it back."""
import socket, sys, os, time, urllib.request

ip, path = sys.argv[1], sys.argv[2]
name = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(path)
body = open(path, 'rb').read()
req = (f"POST /api/lfs/{name} HTTP/1.1\r\nHost: {ip}\r\nContent-Type: text/plain\r\n"
       f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode() + body
s = socket.create_connection((ip, 80), timeout=10)
s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
s.sendall(req)
resp = b""
try:
    while chunk := s.recv(2048):
        resp += chunk
except socket.timeout:
    pass
s.close()
print(resp.split(b"\r\n\r\n", 1)[-1].decode(errors="replace"))
time.sleep(0.5)
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
back = opener.open(f"http://{ip}/api/lfs/{name}", timeout=10).read()
print("read-back OK" if back == body else f"READ-BACK MISMATCH ({len(back)}/{len(body)} bytes)")
sys.exit(0 if back == body else 1)
