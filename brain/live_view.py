"""
Open the live viewer: a page that shows the cells of whatever simulation is
running, as it runs.

    python brain/live_view.py            # then leave it open; start runs in another terminal
    python brain/live_view.py --port 8800 --no-open

It serves `brain/viewer/` and the feed in `brain/results/live/` on this
computer only (127.0.0.1). The simulation writes the feed (brain/live.py);
this script only hands the files to the browser.
"""
import argparse
import http.server
import os
import socketserver
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
VIEWER = os.path.join(HERE, "viewer")
LIVE = os.path.join(HERE, "results", "live")


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        path = path.split("?", 1)[0].split("#", 1)[0]
        if path.startswith("/live/"):
            return os.path.join(LIVE, os.path.basename(path))
        name = os.path.basename(path) or "index.html"
        return os.path.join(VIEWER, name)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    os.makedirs(LIVE, exist_ok=True)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", a.port), Handler) as srv:
        url = f"http://127.0.0.1:{a.port}/"
        print(f"brain-sim live viewer: {url}   (Ctrl-C to stop)")
        if not a.no_open:
            webbrowser.open(url)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            print("\nviewer stopped")
