import pytest

from normas_downloader.converter import (
    aplicar_formato,
    calcular_niveles,
    detectar_division,
    es_denominacion,
    formatear_articulo,
    generar_markdown,
    normalizar,
)


# Tests para normalizar()
@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("Título I", "Título I"),
        ("  Código   Penal  ", "Código Penal"),
        ("Artículo\nprimero", "Artículo primero"),
        ("", ""),
    ],
)
def test_normalizar(entrada, esperado):
    assert normalizar(entrada) == esperado

@pytest.mark.parametrize(
    "texto, alineacion, negrita, esperado",
    [
        ("PARTE GENERAL", "center", False, "parte"),
        ("LIBRO PRIMERO", "center", False, "libro"),
        ("Título I", "center", False, "titulo"),
        ("Capítulo II", None, True, "capitulo"),
        ("Sección 3", "center", False, "seccion"),
        ("Título I", "justify", False, None),
        ("Disposiciones generales", "center", True, None),
        ("Artículo 1.", "center", True, None),
    ],
)
def test_detectar_division(
    texto, alineacion, negrita, esperado
):
    segmento = {
        "texto": texto,
        "alineacion": alineacion,
        "negrita": negrita,
    }

    assert detectar_division(segmento) == esperado

def test_calcular_niveles():
    segmentos = [
        {"texto": "CAPITULO I", "negrita": True},
        {"texto": "LIBRO PRIMERO", "negrita": True},
        {"texto": "TITULO I", "negrita": True},
        {"texto": "TITULO II", "negrita": True},
    ]

    assert calcular_niveles(segmentos) == {
        "libro": 2,
        "titulo": 3,
        "capitulo": 4,
    }

def test_calcular_niveles_sin_libro():
    segmentos = [
        {"texto": "TITULO I", "negrita": True},
        {"texto": "CAPITULO I", "negrita": True},
    ]

    assert calcular_niveles(segmentos) == {
        "titulo": 2,
        "capitulo": 3,
    }

@pytest.mark.parametrize(
    "entrada, esperado",
    [
        (
            "Artículo 1.- Contenido normativo.",
            "**Artículo 1.-** Contenido normativo.",
        ),
        (
            "ARTICULO 2º.- Disposiciones generales.",
            "**ARTICULO 2º.-** Disposiciones generales.",
        ),
        (
            "Art. 3 bis.- Texto incorporado.",
            "**Art. 3 bis.-** Texto incorporado.",
        ),
        (
            "Artículo 4.",
            "**Artículo 4.**",
        ),
        (
            "Texto sin identificación.",
            "Texto sin identificación.",
        ),
    ],
)
def test_formatear_articulo(entrada, esperado):
    assert formatear_articulo(entrada) == esperado

@pytest.mark.parametrize(
    "negrita, cursiva, esperado",
    [
        (False, False, "Texto normativo"),
        (True, False, "**Texto normativo**"),
        (False, True, "*Texto normativo*"),
        (True, True, "***Texto normativo***"),
    ],
)
def test_aplicar_formato(negrita, cursiva, esperado):
    segmento = {
        "texto": "Texto normativo",
        "negrita": negrita,
        "cursiva": cursiva,
    }

    assert aplicar_formato(segmento) == esperado

@pytest.mark.parametrize(
    "texto, alineacion, esperado",
    [
        ("Disposiciones generales", "center", True),
        ("Disposiciones generales", "justify", False),
        ("CAPITULO I", "center", False),
        ("Artículo 1.- Texto.", "center", False),
        ("(Nota Infoleg: texto modificado)", "center", False),
        ("", "center", False),
        ("A" * 201, "center", False),
    ],
)
def test_es_denominacion(texto, alineacion, esperado):
    segmento = {
        "texto": texto,
        "alineacion": alineacion,
    }

    assert es_denominacion(segmento) == esperado

@pytest.fixture
def segmentos_norma():
    return [
        {
            "texto": "LIBRO PRIMERO",
            "alineacion": "center",
        },
        {
            "texto": "Disposiciones generales",
            "alineacion": "center",
        },
        {
            "texto": "TÍTULO I",
            "negrita": True,
        },
        {
            "texto": "Artículo 1.- Objeto de la ley.",
        },
        {
            "texto": "La presente ley será de aplicación general.",
        },
        {
            "texto": "(Nota Infoleg: texto actualizado)",
            "cursiva": True,
        },
    ]

def test_generar_markdown(segmentos_norma):
    esperado = (
        "## LIBRO PRIMERO — Disposiciones generales\n\n"
        "### TÍTULO I\n\n"
        "**Artículo 1.-** Objeto de la ley.\n\n"
        "La presente ley será de aplicación general.\n\n"
        "*(Nota Infoleg: texto actualizado)*\n"
    )

    assert generar_markdown(segmentos_norma) == esperado

def test_division_con_denominacion_propia():
    segmentos = [
        {
            "texto": "TÍTULO I - Disposiciones generales",
            "alineacion": "center",
        },
        {
            "texto": "Texto independiente",
            "alineacion": "center",
        },
    ]

    esperado = (
        "## TÍTULO I - Disposiciones generales\n\n"
        "Texto independiente\n"
    )

    assert generar_markdown(segmentos) == esperado

