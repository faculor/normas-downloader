from unittest.mock import patch
from urllib.error import HTTPError, URLError

import pytest

from normas_downloader.downloader import descargar_html


def test_descargar_html():
    url = "https://example.com/norma.htm"
    html = b"<html><body>Contenido normativo</body></html>"

    with patch(
        "normas_downloader.downloader.urlopen"
    ) as mock_urlopen:

        respuesta = mock_urlopen.return_value
        respuesta.__enter__.return_value.read.return_value = html

        resultado = descargar_html(url)

    assert resultado == html
    assert isinstance(resultado, bytes)
    mock_urlopen.assert_called_once()

def test_parametros_solicitud():
    url = "https://example.com/norma.htm"

    with patch(
        "normas_downloader.downloader.urlopen"
    ) as mock_urlopen:

        respuesta = mock_urlopen.return_value
        respuesta.__enter__.return_value.read.return_value = b"HTML"

        descargar_html(url)

    args, kwargs = mock_urlopen.call_args

    request = args[0]

    assert request.full_url == url
    assert request.get_header("User-agent") == "Mozilla/5.0"
    assert request.get_header("Accept") == (
        "text/html,application/xhtml+xml"
    )
    assert request.get_header("Accept-language") == "es-AR,es;q=0.9"
    assert kwargs["timeout"] == 30

@pytest.mark.parametrize(
    "error",
    [
        URLError("Error de conexión"),
        TimeoutError("Tiempo de espera agotado"),
        HTTPError(
            "https://example.com/norma.htm",
            404,
            "Not Found",
            None,
            None,
        ),
    ],
)
def test_errores_descarga(error):
    with patch(
        "normas_downloader.downloader.urlopen",
        side_effect=error,
    ):
        with pytest.raises(type(error)) as capturado:
            descargar_html("https://example.com/norma.htm")

    assert capturado.value is error

