"""Local recorder for the per-user voice calibration (DECISIONS L16) and the owner's imitation test set.
Usage: python3 server.py [port=8765]  -> open http://127.0.0.1:8765 in a browser (localhost = mic allowed).
Saves WAVs + meta.json under /mnt/data/Auralize/recordings/<session>/ (override with AURALIZE_REC).
Binds to 127.0.0.1 only.
"""
import json, os, re, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('AURALIZE_REC', '/mnt/data/Auralize/recordings')
SAFE = re.compile(r'^[A-Za-z0-9_.-]{1,80}$')


class H(BaseHTTPRequestHandler):
    def _send(self, code, body=b'', ctype='text/plain'):
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        p = urlparse(self.path).path
        if p in ('/', '/index.html'):
            return self._send(200, open(os.path.join(HERE, 'index.html'), 'rb').read(), 'text/html; charset=utf-8')
        if p.startswith('/rec/'):  # play back saved files
            parts = p[5:].split('/')
            if len(parts) == 2 and all(SAFE.match(x) for x in parts):
                f = os.path.join(ROOT, *parts)
                if os.path.exists(f):
                    return self._send(200, open(f, 'rb').read(), 'audio/wav')
        self._send(404, b'not found')

    def do_POST(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        sess, name = q.get('session', ''), q.get('name', '')
        if not SAFE.match(sess) or (u.path == '/save' and not SAFE.match(name)):
            return self._send(400, b'bad name')
        n = int(self.headers.get('Content-Length', 0))
        if n > 50_000_000:
            return self._send(413, b'too big')
        body = self.rfile.read(n)
        d = os.path.join(ROOT, sess); os.makedirs(d, exist_ok=True)
        if u.path == '/save':
            open(os.path.join(d, name + '.wav'), 'wb').write(body)
            return self._send(200, b'ok')
        if u.path == '/meta':
            json.loads(body)  # validate
            open(os.path.join(d, 'meta.json'), 'wb').write(body)
            return self._send(200, b'ok')
        self._send(404, b'not found')

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    os.makedirs(ROOT, exist_ok=True)
    print(f'recorder on http://127.0.0.1:{port}  (saving to {ROOT})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
