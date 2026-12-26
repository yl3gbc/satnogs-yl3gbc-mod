import http.server as h, urllib.request as u, functools as f
class H(h.SimpleHTTPRequestHandler):
    def do_GET(s):
        if s.path != '/api/station': return super().do_GET()
        d = u.urlopen('https://network.satnogs.org/api/stations/2729/', timeout=20).read()
        s.send_response(200); s.send_header('Content-Type', 'application/json'); s.end_headers(); s.wfile.write(d)
h.ThreadingHTTPServer(('127.0.0.1', 8080), f.partial(H, directory='addons/monitor/app/src/monitor/static')).serve_forever()
