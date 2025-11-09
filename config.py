import os

class Config:
    """
    Global configuration for Harbor-UI.
    """

    # Base URL for Harbor instance (without trailing slash)
    HARBOR_URL = os.getenv("HARBOR_URL", "https://registry.homayouni.info")

    # Authentication credentials (Robot or regular user)
    HARBOR_USER = os.getenv("HARBOR_USER", "admin")
    HARBOR_PASSWORD = os.getenv("HARBOR_PASSWORD", "1234")

    # API Version path
    HARBOR_API_VERSION = os.getenv("HARBOR_API_VERSION", "/api/v2.0")

    # Flask Debug Control
    DEBUG = os.getenv("FLASK_DEBUG", "no").lower() in ("1", "true", "yes")

    # Page size for list requests
    PAGE_SIZE = int(os.getenv("PAGE_SIZE", 100))

    # SSL verification toggle (False for self-signed certs)
    SSL_VERIFY = os.getenv("SSL_VERIFY", "false").lower() in ("1", "true", "yes")

    # Cache refresh interval (seconds)
    CACHE_INTERVAL = int(os.getenv("CACHE_INTERVAL", 300))

    # Flask server binding configuration
    HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    PORT = int(os.getenv("FLASK_PORT", 5000))

# instance for direct import
config = Config()
