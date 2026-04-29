from pyotp import TOTP, random_base32
from qrcode import QRCode
from io import BytesIO
import base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.backends import default_backend
import os

AES_KEY = os.environ.get("AES_KEY", "0123456789abcdef0123456789abcdef")

def encrypt_secret(secret: str):
    aesgcm = AESGCM(bytes.fromhex(AES_KEY))
    nonce = os.urandom(12)
    encrypted = aesgcm.encrypt(nonce, secret.encode(), None)
    return f"{nonce.hex()}:{encrypted.hex()}"

def decrypt_secret(encrypted_secret: str):
    nonce, encrypted = encrypted_secret.split(":")
    aesgcm = AESGCM(bytes.fromhex(AES_KEY))
    return aesgcm.decrypt(bytes.fromhex(nonce), bytes.fromhex(encrypted), None).decode()

def generate_qr_code(otpauth_uri):
    qr = QRCode()
    qr.add_data(otpauth_uri)
    qr.make()
    img = qr.make_image()
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()
