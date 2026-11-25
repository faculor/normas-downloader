
from urllib.request import Request, urlopen

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "es-AR,es;q=0.9",
}


def descargar_html(url: str) -> bytes:
    """Descarga el HTML de una norma desde InfoLEG."""

    request = Request(url, headers=HEADERS)

    with urlopen(request, timeout=30) as response:
        return response.read()
