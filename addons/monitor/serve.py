import http.server as h, functools as f, threading, time, api, images, today, satyaml
def route(p, t=time.time): return images.dump() if p == '/api/images' else satyaml.get(t() // 600) if p == '/api/satyaml' else today.get(int(p.split('/')[-1]), t() // 600) if p.startswith('/api/today/') else api.get(p, t() // (3600 if p == '/api/stations' else 60))
class H(h.SimpleHTTPRequestHandler):
    def do_GET(s): s.reply(route(s.path)) if s.path.startswith('/api/') else super().do_GET()
    def reply(s, d): s.send_response(200); s.send_header('Content-Type', 'application/json'); s.end_headers(); s.wfile.write(d)
threading.Thread(target=images.run, daemon=True).start(); h.ThreadingHTTPServer(('127.0.0.1', 8080), f.partial(H, directory='addons/monitor/app/src/monitor/static')).serve_forever()
