# Kori — App Android + intermediario FastAPI (HTTPS) + Arduino UNO R4 WiFi

```
App Android ──HTTPS + login──▶ Intermediario FastAPI (tu PC) ──HTTP + X-Token──▶ Tarjeta
```

## Pasos (misma red WiFi 2,4 GHz para PC, celular y tarjeta)
1. **Tarjeta:** copia `tarjeta/kori/arduino_secrets.example.h` a `arduino_secrets.h`, pon WiFi y un token largo, sube `kori.ino`. El Monitor Serie muestra la IP de la tarjeta.
2. **Intermediario** (carpeta `intermediario`, Windows: `.venv\Scripts\python`, Mac: `.venv/bin/python`):
   ```
   python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
   cp config_ejemplo.py config.py          # ARDUINO_URL = http://IP_TARJETA, TOKEN_TARJETA = el de la tarjeta
   .venv/bin/python crear_usuario.py       # pega la línea en USUARIOS de config.py
   .venv/bin/python crear_certificado.py   # con la IP de tu PC
   ```
   Copia `cert.pem` a `app-android/Kori/app/src/main/res/raw/intermediario_cert.pem` (o pon `RUTA_CERT_APP` en config.py).
3. **Probar sin tarjeta:** `ARDUINO_URL = http://127.0.0.1:8080`, luego `python tarjeta_simulada.py` y, en otra terminal, `python iniciar.py`. Documentación en `https://127.0.0.1:8443/docs`.
4. **Pruebas automáticas:** `python probar.py IP usuario clave` (15 pruebas; ver `evidencia/`).
5. **App:** abre `app-android/Kori` en Android Studio, ejecuta en el celular. Escanea `kori_qr.png` (solo trae la IP, sin secretos) o escribe la IP.

## Reglas de seguridad
- La app solo habla HTTPS y confía solo en tu certificado (`network_security_config.xml`).
- El token de la tarjeta vive solo en `config.py` y en `arduino_secrets.h`. Nunca en la app ni en GitHub.
- Si cambia la IP del PC: `crear_certificado.py` y copiar `cert.pem` a la app.
- Nunca subas `config.py`, `key.pem`, `registro.log` ni `arduino_secrets.h` (ya están en `.gitignore`).

## Estructura del repositorio
- `intermediario/` — servidor FastAPI con HTTPS, login y scripts de prueba.
- `tarjeta/` — sketch Arduino (`kori/kori.ino`) y `arduino_secrets.example.h`.
- `app-android/Kori/` — app Android (Kotlin, Jetpack Compose).
- `evidencia/` — salida de las pruebas y registro de ejemplo.
