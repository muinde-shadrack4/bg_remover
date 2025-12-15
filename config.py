import os

HOST = "0.0.0.0"
PORT = 8000

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(STATIC_DIR, "uploads")
RESULT_DIR = os.path.join(STATIC_DIR, "results")

TRIAL_DURATION = 7 * 24 * 60 * 60  # 7 days
PERMANENT_PREMIUM_KEY = "admin-permanent-2025"


def safe_makedirs(path):
    if os.path.exists(path) and os.path.isfile(path):
        os.remove(path)
    os.makedirs(path, exist_ok=True)


safe_makedirs(STATIC_DIR)
safe_makedirs(UPLOAD_DIR)
safe_makedirs(RESULT_DIR)
