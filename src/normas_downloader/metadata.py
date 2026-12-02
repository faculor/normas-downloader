import re
from datetime import UTC, datetime

import yaml

PATRON_IDENTIFICACION = re.compile(
    r"^(?:TEXTO\s+(?:ACTUALIZADO|ORDENADO)\s+"
    r"DE\s+(?:LA|EL)\s+)?"
    r"(?P<tipo>"
    r"LEY|DECRETO[- ]LEY|DECRETO|"
    r"RESOLUCI[OÓ]N|DISPOSICI[OÓ]N|"
    r"DECISI[OÓ]N\s+ADMINISTRATIVA|CIRCULAR"
    r")"
    r"\s+"
    r"(?:N[°º.]?\s*|NRO\.?\s*)?"
    r"(?P<numero>\d+(?:\.\d{3})*(?:/\d{2,4})?)"
    r"(?![\w/])",
    re.IGNORECASE,
)

PATRON_DENOMINACION = re.compile(
    r"^(?:"
    r"C[OÓ]DIGO|LEY|R[EÉ]GIMEN|"
    r"ESTATUTO|REGLAMENTO|"
    r"DECRETO|RESOLUCI[OÓ]N|DISPOSICI[OÓ]N"
    r")\b",
    re.IGNORECASE,
)

PATRON_FIN_ENCABEZADO = re.compile(
    r"^(?:"
    r"VISTO\b|CONSIDERANDO\b|"
    r"ART[IÍ]CULO\s+\d|ART\.?\s*\d|"
    r"PARTE\s+|LIBRO\s+|T[IÍ]TULO\s+|"
    r"CAP[IÍ]TULO\s+|SECCI[OÓ]N\s+"
    r")",
    re.IGNORECASE,
)

PATRON_TEXTO_ORDENADO = re.compile(
    r"\btexto\s+ordenado\b",
    re.IGNORECASE,
)


def obtener_encabezado(
    segmentos: list[dict],
) -> list[dict]:
    """Delimita el encabezado del documento."""

    encabezado = []

    for segmento in segmentos[:15]:

        texto = " ".join(segmento["texto"].split())

        if PATRON_FIN_ENCABEZADO.match(texto):
            break

        encabezado.append(segmento)

    return encabezado


def extraer_metadata(
    segmentos: list[dict],
) -> dict:
    """Extrae los metadatos básicos de la norma."""

    metadata = {
        "tipo": None,
        "numero": None,
        "denominacion": None,
    }

    encabezado = obtener_encabezado(segmentos)

    for i, segmento in enumerate(encabezado):

        texto = " ".join(segmento["texto"].split())

        identificacion = PATRON_IDENTIFICACION.match(
            texto
        )

        if identificacion and metadata["tipo"] is None:

            metadata["tipo"] = (
                identificacion.group("tipo").lower()
            )

            metadata["numero"] = (
                identificacion.group("numero")
                .replace(".", "")
            )

        if i == 0 and not identificacion:

            if (
                PATRON_DENOMINACION.match(texto)
                and len(texto) <= 200
                and (
                    segmento.get("negrita")
                    or segmento.get("alineacion") == "center"
                )
            ):
                metadata["denominacion"] = texto

    return metadata


def detectar_advertencias_metadata(
    segmentos: list[dict],
    metadata: dict,
) -> list[str]:
    """Detecta posibles ambigüedades de identificación."""

    advertencias = []

    encabezado = obtener_encabezado(segmentos)

    texto = " ".join(
        segmento["texto"]
        for segmento in encabezado
    )

    if (
        metadata.get("tipo") == "decreto"
        and PATRON_TEXTO_ORDENADO.search(texto)
    ):
        advertencias.append(
            "El documento podría corresponder a un decreto "
            "que aprueba el texto ordenado de otra norma. "
            "Verifique el tipo y número de la norma "
            "que desea identificar."
        )

    return advertencias


def completar_metadata(
    metadata: dict,
    url: str,
    estado_indice: str,
    advertencias: list[str],
    version: str = "0.1.0",
) -> dict:
    """Incorpora los metadatos técnicos."""

    return {
        **metadata,
        "fuente": "InfoLEG",
        "url": url,
        "fecha_descarga": (
            datetime.now(UTC).date().isoformat()
        ),
        "version_conversor": version,
        "estado_indice": estado_indice,
        "advertencias": list(advertencias),
    }


def generar_frontmatter(metadata: dict) -> str:
    """Genera el encabezado YAML del Markdown."""

    contenido = yaml.safe_dump(
        metadata,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    )

    return f"---\n{contenido}---\n\n"