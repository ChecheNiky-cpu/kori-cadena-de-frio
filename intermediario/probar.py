"""Pruebas de seguridad automáticas. Con tarjeta_simulada.py e iniciar.py corriendo: python probar.py [IP]"""
import json, ssl, sys, urllib.error, urllib.request
IP = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
CTX = ssl.create_default_context(cafile="cert.pem")
import config
USR, CLAVE = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ("", "")

def llamar(metodo, ruta, cuerpo=None, token=None, ctx=CTX, esquema="https", puerto=8443):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    r = urllib.request.Request(f"{esquema}://{IP}:{puerto}{ruta}", method=metodo, headers=h,
                               data=json.dumps(cuerpo).encode() if cuerpo is not None else None)
    try:
        with urllib.request.urlopen(r, context=ctx if esquema == "https" else None, timeout=5) as x:
            return x.status, json.loads(x.read())
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:
        return type(e).__name__, None

res = []
def prueba(nombre, obtenido, esperado):
    ok = obtenido == esperado; res.append(ok)
    print(f"{'OK  ' if ok else 'FALLA'} {nombre}: esperado {esperado}, obtenido {obtenido}")

c, d = llamar("POST", "/login", {"usuario": USR, "clave": CLAVE}); prueba("Login correcto", c, 200)
tok = d["token"] if d else None
prueba("Sin login: GET /temperatura", llamar("GET", "/temperatura")[0], 401)
prueba("Token falso", llamar("GET", "/temperatura", token="falso")[0], 401)
prueba("Clave incorrecta", llamar("POST", "/login", {"usuario": USR, "clave": "mala-mala-mala"})[0], 401)
prueba("Lectura con sesión", llamar("GET", "/temperatura", token=tok)[0], 200)
prueba("Rango válido", llamar("POST", "/rango", {"min": 2, "max": 5}, tok)[0], 200)
prueba("Dato inválido (rango fuera de -40..125)", llamar("POST", "/rango", {"min": -999, "max": 9999}, tok)[0], 422)
prueba("Dato inválido (min >= max)", llamar("POST", "/rango", {"min": 5, "max": 2}, tok)[0], 422)
prueba("Dato inválido (campo extra)", llamar("POST", "/alarma", {"silenciar": True, "x": 1}, tok)[0], 422)
prueba("Dato inválido (silenciar=1)", llamar("POST", "/alarma", {"silenciar": 1}, tok)[0], 422)
prueba("Silenciar alarma", llamar("POST", "/alarma", {"silenciar": True}, tok)[0], 200)
sin_confianza = ssl.create_default_context()
c = llamar("GET", "/temperatura", token=tok, ctx=sin_confianza)[0]
prueba("Impostor: certificado no confiable", "SSLError" if c == "URLError" else c, "SSLError")
prueba("HTTP plano al puerto HTTPS", llamar("GET", "/temperatura", token=tok, esquema="http")[0] != 200, True)
prueba("Logout", llamar("POST", "/logout", token=tok)[0], 200)
prueba("Token tras logout", llamar("GET", "/temperatura", token=tok)[0], 401)
print(f"\n{sum(res)}/{len(res)} pruebas correctas"); sys.exit(0 if all(res) else 1)
