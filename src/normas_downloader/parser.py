import re
import warnings

from bs4 import BeautifulSoup, NavigableString, Tag


def parsear_html(html: bytes) -> BeautifulSoup:
    """Convierte los bytes descargados en un objeto BeautifulSoup."""

    soup = BeautifulSoup(
        html,
        "html.parser"
    )

    return soup

def normalizar(texto: str) -> str:
    """Normaliza el texto para realizar búsquedas"""
    return " ".join(texto.split()).upper()

def eliminar_indice(segmentos: list[str]) -> list[str]:
    """Elimina el índice temático"""
    normalizados = [normalizar(s) for s in segmentos]
    posicion_indice = next(
        (
            i for i,s in enumerate(normalizados)
            if s in ("INDICE TEMATICO", "ÍNDICE TEMÁTICO", "INDICE TEMÁTICO",
                     "INDICE","ÍNDICE")
        ),
        None
    )
    
    if posicion_indice is None:
        return segmentos
    
    patron = re.compile(
    r"^(LEY|DECRETO|RESOLUCI[OÓ]N)\s+"
    r"(?:N[°º.]?\s*)?[\d./-]+"
)

    identificadores = set()

    for s in normalizados[:posicion_indice]:
        coincidencia = patron.match(s)

        if coincidencia:
            identificadores.add(coincidencia.group(0))
    
    for i in range(posicion_indice + 1, len(segmentos)):
        coincidencia = patron.match(normalizados[i])

        if coincidencia and coincidencia.group(0) in identificadores:
            return segmentos[:posicion_indice] + segmentos[i:]
    
    warnings.warn("No se pudo delimitar el índice")
    
    return segmentos

def extraer_segmentos(raiz: Tag) -> list[str]:

    segmentos = []
    acumulado = []

    bloques = {
        "p", "div", "br",
        "li", "ul", "ol",
        "table", "tr", "td", "th",
        "h1", "h2", "h3", "h4", "h5", "h6",
        "center", "hr", "blockquote"
    }

    ignorar = {
        "script", "style", "header", "map"
    }

    def cerrar():

        texto = " ".join("".join(acumulado).split())

        if texto:
            segmentos.append(texto)

        acumulado.clear()

    def recorrer(nodo):

        if isinstance(nodo, NavigableString):

            if type(nodo) is NavigableString:
                acumulado.append(str(nodo))

        elif isinstance(nodo, Tag):

            if nodo.name in ignorar:
                return

            if nodo.name in bloques:
                cerrar()

            for hijo in nodo.children:
                recorrer(hijo)

            if nodo.name in bloques:
                cerrar()

    recorrer(raiz)
    cerrar()

    return segmentos

def extraer_contenido(soup: BeautifulSoup) -> list[str]:
    """Extrae los segmentos del cuerpo de la norma."""

    raiz = soup.body if soup.body is not None else soup

    segmentos = extraer_segmentos(raiz)

    return eliminar_indice(segmentos)