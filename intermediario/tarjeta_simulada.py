"""Imita la tarjeta Kori en tu PC (puerto 8080). Responde igual que el sketch real."""
import json, math, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
import config

E = {"min": 2.0, "max": 5.0, "silenciada_hasta": 0.0, "alarma": False}
def temp(): return round(4 + 4.5 * math.sin(time.time() / 40), 1)

class H(BaseHTTPRequestHandler):
    def _json(self, c, d):
        b = json.dumps(d).encode(); self.send_response(c)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def estado(self):
        t = temp(); fuera = t < E["min"] or t > E["max"]
        if not fuera: E["alarma"] = False
        elif time.time() >= E["silenciada_hasta"]: E["alarma"] = True
        return {"temp": t, "alarma": E["alarma"], "min": E["min"], "max": E["max"]}
    def do_GET(self):
        if self.headers.get("X-Token") != config.TOKEN_TARJETA:
            return self._json(401, {"error": "no autorizado"})
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/estado": return self._json(200, self.estado())
        if u.path == "/rango":
            try: mn, mx = float(q["min"][0]), float(q["max"][0])
            except (KeyError, ValueError): return self._json(400, {"error": "rango invalido"})
            if mn < -40 or mx > 125 or mn >= mx: return self._json(400, {"error": "rango invalido"})
            E["min"], E["max"] = mn, mx; return self._json(200, self.estado())
        if u.path == "/alarma":
            E["alarma"] = False; E["silenciada_hasta"] = time.time() + 600
            print("[ ALARMA SILENCIADA ]"); return self._json(200, self.estado())
        self._json(404, {"error": "no existe"})
    def log_message(self, *a): pass

if __name__ == "__main__":
    print("Tarjeta simulada en http://127.0.0.1:8080"); HTTPServer(("127.0.0.1", 8080), H).serve_forever()
