from datetime import timedelta

import aiohttp

CEF_URL = "http://127.0.0.1:8080"
REQUEST_INTERVAL = 1.0
STEAM_INTERVAL = 1.5
CEF_TIMEOUT = aiohttp.ClientTimeout(total=5)
HTTP_TIMEOUT = aiohttp.ClientTimeout(total=90)
CATALOG_MAX_AGE = timedelta(days=7)
QUOTE_FORMAT = 3
BREAKER_THRESHOLD = 5
BREAKER_COOLDOWN = timedelta(minutes=2)
