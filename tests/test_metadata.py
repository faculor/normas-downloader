from datetime import UTC, datetime

import pytest
import yaml

from normas_downloader.metadata import (
    completar_metadata,
    detectar_advertencias_metadata,
    extraer_metadata,
    generar_frontmatter,
    obtener_encabezado,
)


@pytest.mark.parametrize(
    "marcador",
    [
        "Artículo 1.-",
        "VISTO",
        "CONSIDERANDO",
        "LIBRO PRIMERO",
        "TÍTULO I",
        "CAPÍTULO I",
    ],
)
def test_obtener_encabezado(marcador):
    encabezado = [
        {"texto": "CODIGO DE PRUEBA"},
        {"texto": "LEY 12345"},
    ]

    segmentos = encabezado + [
        {"texto": marcador},
        {"texto": "Contenido normativo"},
    ]

    assert obtener_encabezado(segmentos) == encabezado

def test_limite_encabezado():
    segmentos = [
        {"texto": f"Segmento {i}"}
        for i in range(20)
    ]

    assert obtener_encabezado(segmentos) == segmentos[:15]

@pytest.mark.parametrize(
    "texto, tipo, numero",
    [
        ("LEY 24.522", "ley", "24522"),
        ("Ley N° 19.550", "ley", "19550"),
        ("Decreto 600/2021", "decreto", "600/2021"),
        ("Resolución 123/2024", "resolución", "123/2024"),
        ("Decreto-Ley 7425/68", "decreto-ley", "7425/68"),
        ("Texto actualizado de la Ley 11.179", "ley", "11179"),
    ],
)
def test_extraer_identificacion(texto, tipo, numero):
    segmentos = [{"texto": texto}]

    resultado = extraer_metadata(segmentos)

    assert resultado["tipo"] == tipo
    assert resultado["numero"] == numero

@pytest.fixture
def segmentos_norma():
    return [
        {
            "texto": "CÓDIGO PENAL DE LA NACIÓN ARGENTINA",
            "alineacion": "center",
        },
        {
            "texto": "LEY 11.179",
            "negrita": True,
        },
        {
            "texto": "LIBRO PRIMERO",
        },
        {
            "texto": "Artículo 1.- Contenido normativo.",
        },
    ]

def test_extraer_metadata(segmentos_norma):
    assert extraer_metadata(segmentos_norma) == {
        "tipo": "ley",
        "numero": "11179",
        "denominacion": "CÓDIGO PENAL DE LA NACIÓN ARGENTINA",
    }

def test_metadata_no_identificada():
    segmentos = [
        {"texto": "Documento sin identificación"},
        {"texto": "Contenido del documento"},
    ]

    assert extraer_metadata(segmentos) == {
        "tipo": None,
        "numero": None,
        "denominacion": None,
    }

def test_advertencia_texto_ordenado():
    segmentos = [
        {"texto": "Decreto 123/2020"},
        {"texto": "Texto ordenado de la Ley 12345"},
        {"texto": "Artículo 1.- Contenido normativo."},
    ]

    metadata = extraer_metadata(segmentos)

    advertencias = detectar_advertencias_metadata(
        segmentos,
        metadata,
    )

    assert len(advertencias) == 1
    assert "texto ordenado" in advertencias[0]

def test_sin_advertencias(segmentos_norma):
    metadata = extraer_metadata(segmentos_norma)

    assert detectar_advertencias_metadata(
        segmentos_norma,
        metadata,
    ) == []

def test_completar_metadata(segmentos_norma):
    metadata = extraer_metadata(segmentos_norma)
    url = "https://example.com/norma.htm"

    resultado = completar_metadata(
        metadata=metadata,
        url=url,
        estado_indice="ausente",
        advertencias=[],
    )

    assert resultado == {
        **metadata,
        "fuente": "InfoLEG",
        "url": url,
        "fecha_descarga": datetime.now(UTC).date().isoformat(),
        "version_conversor": "0.1.0",
        "estado_indice": "ausente",
        "advertencias": [],
    }

def test_generar_frontmatter():
    metadata = {
        "tipo": "ley",
        "numero": "24522",
        "denominacion": "Ley de Concursos y Quiebras",
        "advertencias": [],
    }

    frontmatter = generar_frontmatter(metadata)

    assert frontmatter.startswith("---\n")
    assert frontmatter.endswith("---\n\n")

    contenido = frontmatter.split("---", 2)[1]

    recuperado = yaml.safe_load(contenido)

    assert recuperado == metadata

