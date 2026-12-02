
import re

ORDEN_JERARQUICO = {
    "parte": 0,
    "libro": 1,
    "titulo": 2,
    "capitulo": 3,
    "seccion": 4,
}


PATRON_DIVISION = re.compile(
    r"^(?P<tipo>PARTE|LIBRO|T[IÍ]TULO|"
    r"CAP[IÍ]TULO|SECCI[OÓ]N)\s+"
    r"(?P<numero>"
    r"GENERAL|ESPECIAL|"
    r"PRIMER[OA]?|SEGUND[OA]|TERCER[OA]?|"
    r"CUART[OA]|QUINT[OA]|SEXT[OA]|"
    r"S[EÉ]PTIM[OA]|OCTAV[OA]|NOVEN[OA]|"
    r"D[EÉ]CIM[OA]|[IVXLCDM]+|\d+"
    r")"
    r"(?:\s+(?:BIS|TER|QU[AÁ]TER))?"
    r"(?=\s|[.°º:—–-]|$)",
    re.IGNORECASE,
)


PATRON_ARTICULO = re.compile(
    r"^(?P<identificador>"
    r"(?:ART[IÍ]CULO|ART\.?)\s*"
    r"\d+[°º]?"
    r"(?:\s+(?:bis|ter|qu[aá]ter|"
    r"quinquies|sexies|septies|octies|"
    r"nonies|decies))?"
    r"\s*(?:\.\s*[-–—]?|[-–—:])?"
    r")(?=\s|$)",
    re.IGNORECASE,
)


PATRON_NOTA = re.compile(
    r"^\(?\s*(?:"
    r"Nota\s+Infoleg|"
    r"(?:"
    r"Art[ií]culo|P[aá]rrafo|Inciso|Apartado|"
    r"Parte|Libro|T[ií]tulo|Cap[ií]tulo|Secci[oó]n|"
    r"Denominaci[oó]n|Nombre|Ep[ií]grafe"
    r")"
    r"\s+"
    r"[^.()]{0,100}?"
    r"(?:"
    r"sustituid[oa]|incorporad[oa]|"
    r"derogad[oa]|modificad[oa]|"
    r"reemplazad[oa]"
    r")\b"
    r")",
    re.IGNORECASE,
)


def normalizar(texto: str) -> str:
    """Normaliza los espacios sin modificar el contenido."""
    return " ".join(texto.split())


def detectar_division(segmento: dict) -> str | None:
    """Reconoce divisiones jerárquicas explícitas."""

    texto = normalizar(segmento["texto"])

    coincidencia = PATRON_DIVISION.match(texto)

    if not coincidencia:
        return None

    if not (
        segmento.get("alineacion") == "center"
        or segmento.get("negrita")
    ):
        return None

    tipo = coincidencia.group("tipo").lower()

    equivalencias = {
        "título": "titulo",
        "capítulo": "capitulo",
        "sección": "seccion",
    }

    return equivalencias.get(tipo, tipo)


def detectar_articulo(texto: str) -> re.Match | None:
    """Reconoce el identificador inicial de un artículo."""
    return PATRON_ARTICULO.match(texto)


def es_nota(texto: str) -> bool:
    """Detecta notas editoriales explícitas."""
    return bool(PATRON_NOTA.match(texto))


def es_denominacion(segmento: dict) -> bool:
    """
    Determina si un segmento puede ser la denominación
    de la división jerárquica inmediatamente anterior.
    """

    texto = normalizar(segmento["texto"])

    if not texto:
        return False

    if detectar_division(segmento):
        return False

    if detectar_articulo(texto):
        return False

    if es_nota(texto):
        return False

    if segmento.get("alineacion") != "center":
        return False

    if len(texto) > 200:
        return False

    return True


def aplicar_formato(segmento: dict) -> str:
    """Conserva el formato general de un segmento."""

    texto = normalizar(segmento["texto"])

    if segmento.get("negrita"):
        texto = f"**{texto}**"

    if segmento.get("cursiva"):
        texto = f"*{texto}*"

    return texto


def formatear_articulo(texto: str) -> str:
    """Resalta el identificador sin reescribir el artículo."""

    coincidencia = detectar_articulo(texto)

    if not coincidencia:
        return texto

    identificador = coincidencia.group(
        "identificador"
    ).strip()

    contenido = texto[coincidencia.end():].strip()

    if contenido:
        return f"**{identificador}** {contenido}"

    return f"**{identificador}**"


def calcular_niveles(
    segmentos: list[dict],
) -> dict[str, int]:
    """
    Asigna niveles Markdown según las divisiones
    presentes en la norma.
    """

    divisiones = {
        tipo
        for segmento in segmentos
        if (tipo := detectar_division(segmento))
    }

    divisiones_ordenadas = sorted(
        divisiones,
        key=ORDEN_JERARQUICO.get,
    )

    return {
        tipo: min(nivel, 6)
        for nivel, tipo in enumerate(
            divisiones_ordenadas,
            start=2,
        )
    }


def generar_markdown(
    segmentos: list[dict],
) -> str:
    """Convierte segmentos normativos en Markdown."""

    niveles = calcular_niveles(segmentos)

    resultado = []
    i = 0

    while i < len(segmentos):

        segmento = segmentos[i]
        texto = normalizar(segmento["texto"])

        if not texto:
            i += 1
            continue

        tipo = detectar_division(segmento)

        # Divisiones jerárquicas
        if tipo:

            nivel = niveles[tipo]
            encabezado = texto

            # Buscar una denominación asociada
            if i + 1 < len(segmentos):

                siguiente = segmentos[i + 1]

                coincidencia = PATRON_DIVISION.match(
                    texto
                )

                resto = texto[
                    coincidencia.end():
                ].strip(" .:-–—")

                if not resto and es_denominacion(
                    siguiente
                ):
                    denominacion = normalizar(
                        siguiente["texto"]
                    )

                    encabezado += f" — {denominacion}"
                    i += 1

            resultado.append(
                f"{'#' * nivel} {encabezado}"
            )

        # Artículos
        elif detectar_articulo(texto):

            resultado.append(
                formatear_articulo(texto)
            )

        # Resto del contenido
        else:

            resultado.append(
                aplicar_formato(segmento)
            )

        i += 1

    return "\n\n".join(resultado) + "\n"
