from http.server import HTTPServer
from core.handler import SecureBackgroundRemoverHandler
from config import HOST, PORT

if __name__ == "__main__":
    print("PixelCut Pro — Fully Working & Secure")
    print(f"Open in browser → http://localhost:{PORT}")
    print("Upload any photo → instant background removal + download")
    print("Press Ctrl+C to stop\n")

    try:
        server = HTTPServer((HOST, PORT), SecureBackgroundRemoverHandler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped. Bye!")
