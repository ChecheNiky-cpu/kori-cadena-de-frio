"""Crea key.pem y cert.pem (autofirmado) con la IP de este PC. Uso: python crear_certificado.py [IP]"""
import datetime, ipaddress, pathlib, shutil, socket, sys
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

if __name__ == "__main__":
    ip = sys.argv[1] if len(sys.argv) > 1 else (input(f"IP de este PC [{ip_local()}]: ").strip() or ip_local())
    ipaddress.ip_address(ip)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    nombre = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Kori intermediario")])
    ahora = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(nombre).issuer_name(nombre).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(ahora)
            .not_valid_after(ahora + datetime.timedelta(days=365))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip)),
                                                        x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .sign(key, hashes.SHA256()))
    pathlib.Path("key.pem").write_bytes(key.private_bytes(serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
    pathlib.Path("cert.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    pathlib.Path("cert_ip.txt").write_text(ip)
    print(f"Listo: key.pem y cert.pem para {ip}")
    try:
        import config
        if config.RUTA_CERT_APP:
            shutil.copy("cert.pem", pathlib.Path(config.RUTA_CERT_APP) / "intermediario_cert.pem")
            print("cert.pem copiado a la app")
    except ImportError:
        pass
