import base64, hashlib, hmac, json, logging, secrets, time, urllib.error, urllib.request
from typing import Annotated, Optional
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, StrictBool, model_validator
import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                    handlers=[logging.FileHandler("registro.log", encoding="utf-8"), logging.StreamHandler()])
registro = logging.getLogger("kori")
app = FastAPI(title="Kori intermediario")
SESIONES: dict = {}
FALLOS: dict = {}          # ip -> instantes de logins fallidos
_directo = urllib.request.build_opener(urllib.request.ProxyHandler({}))
Temp = Annotated[float, Field(strict=True, ge=-40, le=125)]

class Credenciales(BaseModel):
    model_config = {"extra": "forbid"}
    usuario: str = Field(min_length=1, max_length=32)
    clave: str = Field(min_length=1, max_length=64)

class Sesion(BaseModel):
    token: str
    usuario: str
    vence_en_segundos: int

class Rango(BaseModel):
    model_config = {"extra": "forbid"}
    min: Temp
    max: Temp
    @model_validator(mode="after")
    def orden(self):
        if self.min >= self.max:
            raise ValueError("min debe ser menor que max")
        return self

class OrdenAlarma(BaseModel):
    model_config = {"extra": "forbid"}
    silenciar: StrictBool

class Lectura(BaseModel):
    temp: float
    alarma: bool
    min: float
    max: float

def ip_de(r: Request) -> str:
    return r.client.host if r.client else "?"

def verificar_clave(clave: str, guardada: str) -> bool:
    try:
        _, it, sal, h = guardada.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", clave.encode(), base64.b64decode(sal), int(it))
        return hmac.compare_digest(calc, base64.b64decode(h))
    except Exception:
        return False

bearer = HTTPBearer(auto_error=False)
def usuario_actual(c: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> str:
    if c is None:
        raise HTTPException(401, "Falta el token: inicia sesión")
    s = SESIONES.get(c.credentials)
    if s is None or s["vence"] < time.time():
        raise HTTPException(401, "Sesión inválida o vencida")
    return s["usuario"]

def pedir_a_tarjeta(ruta: str) -> dict:
    orden = urllib.request.Request(config.ARDUINO_URL + ruta, headers={"X-Token": config.TOKEN_TARJETA})
    try:
        with _directo.open(orden, timeout=5) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError:
        raise HTTPException(502, "La tarjeta rechazó la orden")
    except (urllib.error.URLError, OSError, ValueError):
        raise HTTPException(504, "La tarjeta no responde")

@app.post("/login", response_model=Sesion)
def login(d: Credenciales, request: Request):
    ip, ahora = ip_de(request), time.time()
    FALLOS[ip] = [t for t in FALLOS.get(ip, []) if ahora - t < 60]
    if len(FALLOS[ip]) >= 5:
        registro.warning("%s LOGIN BLOQUEADO (demasiados intentos)", ip)
        raise HTTPException(429, "Demasiados intentos: espera un minuto")
    usuario = d.usuario.strip().lower()
    guardada = config.USUARIOS.get(usuario)
    if guardada is None or not verificar_clave(d.clave, guardada):
        FALLOS[ip].append(ahora)
        registro.warning("%s LOGIN FALLIDO usuario=%s", ip, usuario)
        raise HTTPException(401, "Usuario o clave incorrectos")
    for t in [t for t, s in SESIONES.items() if s["vence"] < ahora]:
        del SESIONES[t]
    token = secrets.token_urlsafe(32)
    SESIONES[token] = {"usuario": usuario, "vence": ahora + config.SESION_MINUTOS * 60}
    registro.info("%s LOGIN OK usuario=%s", ip, usuario)
    return Sesion(token=token, usuario=usuario, vence_en_segundos=int(config.SESION_MINUTOS * 60))

@app.post("/logout")
def logout(request: Request, c: Optional[HTTPAuthorizationCredentials] = Depends(bearer), u: str = Depends(usuario_actual)):
    SESIONES.pop(c.credentials, None)
    registro.info("%s LOGOUT usuario=%s", ip_de(request), u)
    return {"ok": True}

@app.get("/temperatura", response_model=Lectura)
def temperatura(u: str = Depends(usuario_actual)):
    d = pedir_a_tarjeta("/estado")
    return Lectura(temp=d["temp"], alarma=bool(d["alarma"]), min=d["min"], max=d["max"])

@app.post("/rango", response_model=Lectura)
def rango(r: Rango, request: Request, u: str = Depends(usuario_actual)):
    d = pedir_a_tarjeta(f"/rango?min={r.min}&max={r.max}")
    registro.info("%s %s RANGO %s a %s", ip_de(request), u, r.min, r.max)
    return Lectura(temp=d["temp"], alarma=bool(d["alarma"]), min=d["min"], max=d["max"])

@app.post("/alarma", response_model=Lectura)
def alarma(o: OrdenAlarma, request: Request, u: str = Depends(usuario_actual)):
    d = pedir_a_tarjeta("/alarma?silenciar=1" if o.silenciar else "/estado")
    registro.info("%s %s ALARMA %s", ip_de(request), u, "SILENCIADA" if o.silenciar else "consulta")
    return Lectura(temp=d["temp"], alarma=bool(d["alarma"]), min=d["min"], max=d["max"])
