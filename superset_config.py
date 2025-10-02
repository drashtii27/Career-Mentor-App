import os

SECRET_KEY = "6zrbfXPyxmV7UEXdog+5g8ubMK5QR8p0s3aJDZRyaoIpvt2Kfz2d871m"
SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(os.path.dirname(__file__), "superset.db")
AUTH_PASSWORD_HASH = "pbkdf2_sha256"
