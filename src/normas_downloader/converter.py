import re
import unicodedata

JERARQUIA = [
    "PARTE",
    "LIBRO",
    "TITULO",
    "CAPITULO",
    "SECCION",
    "PARAGRAFO"
]

PATRON_ENCABEZADO = re.compile(
    r"^(PARTE|LIBRO|TITULO|CAPITULO|SECCION|PARAGRAFO)"
    r"\s+(.+)$"
)

def normalizar_encabezado(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto)
    
    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )
    
    return " ".join(texto.split()).upper()

def detectar_encabezados(segmentos: list[str]) -> list[dict]:

    encabezados = []

    for i, segmento in enumerate(segmentos):

        texto = normalizar_encabezado(segmento)
        coincidencia = PATRON_ENCABEZADO.fullmatch(texto)

        if coincidencia:

            denominacion = None
            posicion_denominacion = None

            if i + 1 < len(segmentos):

                siguiente = segmentos[i + 1]
                siguiente_normalizado = normalizar_encabezado(siguiente)

                if (
                    not PATRON_ENCABEZADO.fullmatch(siguiente_normalizado)
                    and not re.match(
                        r"^(ARTICULO|ART\b)",
                        siguiente_normalizado
                    )
                    and len(siguiente) <= 200
                ):
                    denominacion = siguiente
                    posicion_denominacion = i + 1

            encabezados.append({
                "posicion": i,
                "tipo": coincidencia.group(1),
                "texto": segmento,
                "denominacion": denominacion,
                "posicion_denominacion": posicion_denominacion
            })

    return encabezados

def determinar_niveles(encabezados: list[dict]) -> dict:

    tipos_presentes = {
        e["tipo"] for e in encabezados
    }

    estructura = [
        tipo for tipo in JERARQUIA
        if tipo in tipos_presentes
    ]

    return {
        tipo: min(nivel, 6)
        for nivel, tipo in enumerate(estructura, start=2)
    }

def generar_markdown(segmentos: list[str]) -> str:

    encabezados = detectar_encabezados(segmentos)
    niveles = determinar_niveles(encabezados)

    mapa_encabezados = {
        e["posicion"]: e
        for e in encabezados
    }

    omitir = {
        e["posicion_denominacion"]
        for e in encabezados
        if e["posicion_denominacion"] is not None
    }

    resultado = []

    for i, segmento in enumerate(segmentos):

        if i in omitir:
            continue

        if i in mapa_encabezados:

            encabezado = mapa_encabezados[i]
            nivel = niveles[encabezado["tipo"]]

            texto = encabezado["texto"]

            if encabezado["denominacion"]:
                texto += " — " + encabezado["denominacion"]

            resultado.append(f"{'#' * nivel} {texto}")

        else:
            resultado.append(segmento)

    return "\n\n".join(resultado)