#!/usr/bin/env python3
"""Local-only installer server. Not a production/public server."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import threading
import webbrowser


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--open', action='store_true', help='Open the local installer in your default browser.')
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Use an unprivileged port from 1024 to 65535.')
    directory = Path(__file__).resolve().parents[1] / 'web'

    class Handler(SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            super().end_headers()

    url = f'http://localhost:{args.port}/'
    try:
        with ThreadingHTTPServer(('127.0.0.1', args.port), partial(Handler, directory=str(directory))) as server:
            print(f'Open {url} in desktop Chrome or Edge. Ctrl+C stops this server.', flush=True)
            if args.open:
                threading.Timer(.5, lambda: webbrowser.open(url)).start()
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    except OSError as exc:
        raise SystemExit(f'Cannot start the installer server: {exc}. Try --port 8001.')


if __name__ == '__main__':
    main()
