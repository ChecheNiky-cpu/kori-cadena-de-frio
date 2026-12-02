"""Imprime la línea para USUARIOS en config.py. Uso: python crear_usuario.py"""
import base64, getpass, hashlib, os
usuario = input("Usuario: ").strip().lower()
clave = getpass.getpass("Clave (mín. 10 caracteres): ")
assert len(clave) >= 10, "Clave demasiado corta"
sal = os.urandom(16)
h = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal, 200_000)
print(f'\n    "{usuario}": "pbkdf2_sha256$200000${base64.b64encode(sal).decode()}${base64.b64encode(h).decode()}",')
