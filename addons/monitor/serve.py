import http.server as h, functools as f, threading, time, api, images, today
class H(h.SimpleHTTPRequestHandler):
    def do_GET(s): s.reply(images.dump() if s.path == '/api/images' else today.get(int(s.path.split('/')[-1]), time.time() // 600) if s.path.startswith('/api/today/') else api.get(s.path, time.time() // (3600 if s.path == '/api/stations' else 60))) if s.path.startswith('/api/') else super().do_GET()
    def reply(s, d): s.send_response(200); s.send_header('Content-Type', 'application/json'); s.end_headers(); s.wfile.write(d)
threading.Thread(target=images.run, daemon=True).start(); h.ThreadingHTTPServer(('127.0.0.1', 8080), f.partial(H, directory='addons/monitor/app/src/monitor/static')).serve_forever()
