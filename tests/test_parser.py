import pytest
from bs4 import BeautifulSoup

from normas_downloader.parser import (
    extraer_segmentos,
    normalizar,
    parsear_html,
    separar_indice,
)


def test_parsear_html():
    html = b"<html><body><p>Articulo 1.</p></body></html>"

    soup = parsear_html(html)

    assert isinstance(soup, BeautifulSoup)
    assert soup.p.get_text() == "Articulo 1."


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("Título", "TITULO"),
        ("  Libro   Primero  ", "LIBRO PRIMERO"),
        ("Código\nPenal", "CODIGO PENAL"),
        ("", ""),
        ("Artículo 1º", "ARTICULO 1º"),
        ("Sección\tSegunda", "SECCION SEGUNDA"),
    ],
)
def test_normalizar(entrada, esperado):
    assert normalizar(entrada) == esperado

def test_extraer_segmentos_basicos():
    html = b"""
    <html>
        <body>
            <p>Primer parrafo.</p>
            <p>Segundo parrafo.</p>
        </body>
    </html>
    """

    soup = parsear_html(html)
    segmentos = extraer_segmentos(soup.body)

    assert len(segmentos) == 2

    assert segmentos[0]["texto"] == "Primer parrafo."
    assert segmentos[1]["texto"] == "Segundo parrafo."

    assert segmentos[0]["posicion"] == 0
    assert segmentos[1]["posicion"] == 1

    assert segmentos[0]["etiqueta"] == "p"
    assert segmentos[1]["etiqueta"] == "p"

def test_extraer_formato():
    html = b"""
    <body>
        <p align="center"><b>TITULO I</b></p>
        <p>Texto con <b>negrita parcial</b>.</p>
        <p><i>Nota editorial.</i></p>
    </body>
    """

    soup = parsear_html(html)
    segmentos = extraer_segmentos(soup.body)

    assert len(segmentos) == 3

    assert segmentos[0]["alineacion"] == "center"
    assert segmentos[0]["negrita"] is True
    assert segmentos[0]["negrita_parcial"] is False

    assert segmentos[1]["negrita"] is False
    assert segmentos[1]["negrita_parcial"] is True

    assert segmentos[2]["cursiva"] is True
    assert segmentos[2]["cursiva_parcial"] is False

def test_ignorar_etiquetas():
    html = b"""
    <body>
        <script>codigo javascript</script>
        <style>p { color: red; }</style>
        <header>Encabezado irrelevante</header>
        <map>Contenido del mapa</map>
        <p>Contenido normativo.</p>
    </body>
    """

    soup = parsear_html(html)
    segmentos = extraer_segmentos(soup.body)

    assert len(segmentos) == 1
    assert segmentos[0]["texto"] == "Contenido normativo."

@pytest.fixture
def segmentos_html():
    html = b"""
    <html>
        <body>
            <div align="center">
                <p><b>TITULO I</b></p>
                <p>Disposiciones generales</p>
            </div>

            <p>
                <a name="art1"></a>
                Articulo 1. Contenido normativo.
            </p>

            <p>
                Ver <a href="#art1">articulo 1</a>.
            </p>

            <table>
                <tr>
                    <td>Contenido de tabla.</td>
                </tr>
            </table>
        </body>
    </html>
    """

    soup = parsear_html(html)

    return extraer_segmentos(soup.body)

def test_contexto_heredado(segmentos_html):
    assert len(segmentos_html) == 5

    assert segmentos_html[0]["alineacion"] == "center"
    assert segmentos_html[1]["alineacion"] == "center"

    assert segmentos_html[0]["negrita"] is True
    assert segmentos_html[1]["negrita"] is False

    assert segmentos_html[2]["alineacion"] is None

def test_conservar_anclas(segmentos_html):
    segmento = segmentos_html[2]

    assert segmento["anclas"] == ["art1"]
    assert segmento["texto"] == (
        "Articulo 1. Contenido normativo."
    )

def test_conservar_enlaces(segmentos_html):
    segmento = segmentos_html[3]

    assert segmento["enlaces"] == [
        {
            "href": "#art1",
            "texto": "articulo 1",
        }
    ]

    assert segmento["texto"] == "Ver articulo 1."

def test_detectar_tablas(segmentos_html):
    assert segmentos_html[4]["en_tabla"] is True
    assert segmentos_html[4]["etiqueta"] == "td"

    assert segmentos_html[4]["texto"] == (
        "Contenido de tabla."
    )

    assert all(
        not segmento["en_tabla"]
        for segmento in segmentos_html[:4]
    )

def test_indice_ausente(segmentos_html):
    resultado = separar_indice(segmentos_html)

    assert resultado.estado_indice == "ausente"
    assert resultado.indice == []
    assert resultado.cuerpo == segmentos_html
    assert resultado.advertencias == []
    
@pytest.fixture
def segmentos_con_indice():
    html = b"""
    <body>
        <p align="center">CODIGO DE PRUEBA</p>
        <p align="center">LEY 12345</p>

        <p align="center">INDICE</p>
        <p><a href="#titulo1">TITULO I</a></p>
        <p><a href="#titulo2">TITULO II</a></p>

        <p align="center">CODIGO DE PRUEBA</p>
        <p align="center">LEY 12345</p>

        <p id="titulo1">TITULO I</p>
        <p>Articulo 1. Primer articulo.</p>

        <p id="titulo2">TITULO II</p>
        <p>Articulo 2. Segundo articulo.</p>
    </body>
    """

    soup = parsear_html(html)

    return extraer_segmentos(soup.body)

def test_indice_separado(segmentos_con_indice):
    resultado = separar_indice(segmentos_con_indice)

    assert resultado.estado_indice == "separado"
    assert resultado.advertencias == []

    assert [
        s["texto"] for s in resultado.indice
    ] == [
        "CODIGO DE PRUEBA",
        "LEY 12345",
        "INDICE",
        "TITULO I",
        "TITULO II",
    ]

    assert [
        s["texto"] for s in resultado.cuerpo
    ] == [
        "CODIGO DE PRUEBA",
        "LEY 12345",
        "TITULO I",
        "Articulo 1. Primer articulo.",
        "TITULO II",
        "Articulo 2. Segundo articulo.",
    ]

def test_indice_indeterminado():
    html = b"""
    <body>
        <p>LEY 12345</p>
        <p>INDICE</p>
        <p>TITULO I</p>
        <p>Articulo 1. Contenido normativo.</p>
    </body>
    """

    soup = parsear_html(html)
    segmentos = extraer_segmentos(soup.body)

    resultado = separar_indice(segmentos)

    assert resultado.estado_indice == "indeterminado"
    assert resultado.indice == []
    assert resultado.cuerpo == segmentos
    assert resultado.advertencias

def test_integridad_separacion_indice(
    segmentos_con_indice,
):
    resultado = separar_indice(segmentos_con_indice)

    reconstruidos = sorted(
        resultado.cuerpo + resultado.indice,
        key=lambda s: s["posicion"],
    )

    assert reconstruidos == segmentos_con_indice



def test_integridad_encabezado_repetido():
    html = b"""
    <body>
        <p>LEY 12345</p>
        <p>INDICE</p>
        <p>TITULO I</p>
        <p>CAPITULO I</p>
        <p>LEY 12345</p>
        <p>Articulo 1. Contenido normativo.</p>
    </body>
    """

    soup = parsear_html(html)
    segmentos = extraer_segmentos(soup.body)

    resultado = separar_indice(segmentos)

    assert resultado.estado_indice == "separado"

    reconstruidos = sorted(
        resultado.cuerpo + resultado.indice,
        key=lambda s: s["posicion"],
    )

    assert reconstruidos == segmentos