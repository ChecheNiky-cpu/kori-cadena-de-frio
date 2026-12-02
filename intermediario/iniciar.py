"""Arranca el intermediario con HTTPS (puerto 8443) y muestra la IP y el QR para la app."""
import pathlib, uvicorn
from crear_certificado import ip_local
import config

ip, cert_ip = ip_local(), (pathlib.Path("cert_ip.txt").read_text().strip() if pathlib.Path("cert_ip.txt").exists() else "?")
print(f"\nIntermediario Kori (HTTPS)\n  IP de este PC:  {ip}\n  En la app:      {ip}  (puerto 8443)\n  Tarjeta:        {config.ARDUINO_URL}")
if ip != cert_ip:
    print(f"  ATENCIÓN: el certificado es para {cert_ip}. Ejecuta crear_certificado.py y copia cert.pem a la app.")
try:
    import qrcode; qrcode.make(f"kori://{ip}").save("kori_qr.png"); print("  QR con la IP: kori_qr.png (no contiene secretos)")
except ImportError:
    pass
uvicorn.run("main:app", host="0.0.0.0", port=8443, ssl_keyfile="key.pem", ssl_certfile="cert.pem")
