# deployment/windows/setup_helper.py

# ------------------------------------------------------------
# Small helpers for install.ps1 (kept in Python: easier to get file
# encodings and certificates right than in PowerShell 5.1).
#
#   python setup_helper.py env    <backend dir>           create backend/.env once
#   python setup_helper.py cert   <backend dir> [names]   self-signed HTTPS certificate
#   python setup_helper.py users  <backend dir>           prints how many users exist
# ------------------------------------------------------------

import datetime
import ipaddress
import os
import secrets
import socket
import sys


def make_env(backend):
    """backend/.env from .env.example with a new random SECRET_KEY. Never overwrites."""
    path = os.path.join(backend, ".env")
    if os.path.exists(path):
        print(".env finns redan - lämnas orörd")
        return
    example = os.path.join(backend, ".env.example")
    lines = open(example, encoding="utf-8").read().splitlines() if os.path.exists(example) else []
    out, seen = [], set()
    for line in lines:
        key = line.split("=", 1)[0].strip() if "=" in line and not line.lstrip().startswith("#") else None
        if key == "SECRET_KEY":
            line = f"SECRET_KEY={secrets.token_urlsafe(48)}"
        elif key == "DATABASE_URL":
            line = "DATABASE_URL=sqlite:///./app.db"
        elif key == "CORS_ALLOWED_ORIGINS":
            line = "CORS_ALLOWED_ORIGINS="     # the app is served by the backend itself
        if key:
            seen.add(key)
        out.append(line)
    if "SECRET_KEY" not in seen:
        out.insert(0, f"SECRET_KEY={secrets.token_urlsafe(48)}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    print(".env skapad med en ny hemlig nyckel")


def make_cert(backend, names):
    """Self-signed certificate valid 5 years for this computer's names / IPs."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    folder = os.path.join(backend, "certs")
    cert_path, key_path = os.path.join(folder, "cert.pem"), os.path.join(folder, "key.pem")
    if os.path.exists(cert_path) and os.path.exists(key_path):
        print("Certifikat finns redan - lämnas orört")
        return
    os.makedirs(folder, exist_ok=True)

    host = socket.gethostname()
    dns = {"localhost", host, *[n for n in names if n]}
    ips = {"127.0.0.1"}
    try:
        ips.update(socket.gethostbyname_ex(host)[2])
    except OSError:
        pass
    san = [x509.DNSName(n) for n in sorted(dns)] + \
          [x509.IPAddress(ipaddress.ip_address(i)) for i in sorted(ips)]

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, host),
                         x509.NameAttribute(NameOID.ORGANIZATION_NAME, "SafetyVision")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder()
            .subject_name(subject).issuer_name(subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(minutes=5))
            .not_valid_after(now + datetime.timedelta(days=5 * 365))
            .add_extension(x509.SubjectAlternativeName(san), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .sign(key, hashes.SHA256()))
    with open(key_path, "wb") as f:
        f.write(key.private_bytes(serialization.Encoding.PEM,
                                  serialization.PrivateFormat.TraditionalOpenSSL,
                                  serialization.NoEncryption()))
    with open(cert_path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    print("Certifikat skapat för: " + ", ".join(sorted(dns) + sorted(ips)))


def count_users(backend):
    os.chdir(backend)
    sys.path.insert(0, backend)
    from infrastructure.persistence.db import Base, engine, SessionLocal, ensure_schema
    from domain.entities.users import User
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    db = SessionLocal()
    try:
        print(db.query(User).count())
    finally:
        db.close()


if __name__ == "__main__":
    cmd, backend = sys.argv[1], os.path.abspath(sys.argv[2])
    if cmd == "env":
        make_env(backend)
    elif cmd == "cert":
        make_cert(backend, sys.argv[3:])
    elif cmd == "users":
        count_users(backend)
    else:
        sys.exit(f"okänt kommando: {cmd}")
