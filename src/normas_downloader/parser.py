import re
import unicodedata
from typing import Literal, NamedTuple

from bs4 import BeautifulSoup, NavigableString, Tag

BLOQUES = set(['p', 'div', 'br', 'li', 'ul', 'ol', 'table', 'tr', 'td', 'th', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'center', 'hr', 'blockquote'])
IGNORAR = {'script', 'style', 'header', 'map'}
MARCADORES = {'INDICE', 'INDICE TEMATICO'}
IDENTIFICADOR = re.compile(r'^(?:TEXTO ACTUALIZADO DE LA )?(LEY|DECRETO|RESOLUCION)\s+(?:N[°º.]?\s*)?([0-9][0-9./-]*)')
NOMBRE = re.compile(r'^(?:CODIGO|LEY|REGIMEN|ESTATUTO|REGLAMENTO)\s+[A-Z]')
ROTULO = re.compile(r'^(?:PARTE|LIBRO|TITULO|CAPITULO|SECCION|PARAGRAFO)\s+(?:[IVXLCDM]+\b|\d+|GENERAL\b|ESPECIAL\b|UNICO\b)')
ARTICULO = re.compile(r'^(?:ARTICULO|ART\.?)\s*\d')


class ResultadoParser(NamedTuple):
    cuerpo: list[dict]
    indice: list[dict]
    estado_indice: Literal["ausente", "separado", "indeterminado"]
    advertencias: list[str]


def parsear_html(html: bytes) -> BeautifulSoup:
    return BeautifulSoup(html, 'html.parser')


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize('NFD', texto)
    return ' '.join(''.join(c for c in texto if unicodedata.category(c) != 'Mn').split()).upper()


def actualizar_contexto(nodo: Tag, contexto: dict) -> dict:
    nuevo = contexto.copy()
    estilo = {}
    for declaracion in nodo.get('style', '').split(';'):
        clave, sep, valor = declaracion.partition(':')
        if sep:
            estilo[clave.strip().lower()] = valor.strip().lower().removesuffix('!important').strip()
    alineacion = estilo.get('text-align', nodo.get('align', 'center' if nodo.name == 'center' else ''))
    if alineacion in {'left', 'right', 'center', 'justify', 'start', 'end'}:
        nuevo['alineacion'] = alineacion
    if nodo.name in {'b', 'strong', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'th'}:
        nuevo['negrita'] = True
    if nodo.name in {'i', 'em'}:
        nuevo['cursiva'] = True
    peso = estilo.get('font-weight', '')
    if peso in {'normal', 'bold'} or peso.isdigit():
        nuevo['negrita'] = peso == 'bold' or (peso.isdigit() and int(peso) >= 600)
    if estilo.get('font-style') in {'normal', 'italic', 'oblique'}:
        nuevo['cursiva'] = estilo['font-style'] != 'normal'
    if nodo.name in BLOQUES - {'br', 'hr'}:
        nuevo['etiqueta'] = nodo.name
    if nodo.name == 'table':
        nuevo['en_tabla'] = True
    if nodo.name == 'a' and nodo.has_attr('href'):
        nuevo['enlace'] = nodo
    return nuevo


def extraer_segmentos(raiz: Tag) -> list[dict]:
    segmentos, acumulado, anclas = [], [], []
    inicial = dict(etiqueta=None, alineacion=None, negrita=False,
                   cursiva=False, en_tabla=False, enlace=None)

    def cerrar():
        texto = ' '.join(''.join(t for t, _ in acumulado).split())
        if texto:
            significativos = [c for t, c in acumulado if t.strip()]
            primero = significativos[0]
            segmento = dict(posicion=len(segmentos), texto=texto,
                            etiqueta=primero['etiqueta'],
                            alineacion=primero['alineacion'] if all(c['alineacion'] == primero['alineacion'] for c in significativos) else None,
                            anclas=list(dict.fromkeys(anclas)), enlaces=[],
                            en_tabla=any(c['en_tabla'] for c in significativos))
            for campo in ('negrita', 'cursiva'):
                valores = [c[campo] for c in significativos]
                segmento[campo] = all(valores)
                segmento[campo + '_parcial'] = any(valores) and not all(valores)
            enlaces = {}
            for t, c in acumulado:
                enlace = c['enlace']
                if enlace is not None:
                    registro = enlaces.setdefault(id(enlace), {'href': enlace['href'], 'texto': ''})
                    registro['texto'] += t
            segmento['enlaces'] = [dict(href=e['href'], texto=' '.join(e['texto'].split())) for e in enlaces.values()]
            segmentos.append(segmento)
            anclas.clear()
        acumulado.clear()

    def recorrer(nodo, contexto):
        if type(nodo) is NavigableString:
            acumulado.append((str(nodo), contexto))
        elif isinstance(nodo, Tag):
            if nodo.name in IGNORAR:
                return
            bloque = nodo.name in BLOQUES
            if bloque:
                cerrar()
            nuevo = actualizar_contexto(nodo, contexto)
            for atributo in ('id', 'name') if nodo.name == 'a' else ('id',):
                if nodo.get(atributo):
                    anclas.append(nodo[atributo])
            for hijo in nodo.children:
                recorrer(hijo, nuevo)
            if bloque:
                cerrar()

    recorrer(raiz, inicial)
    cerrar()
    return segmentos


def clave_identificador(texto: str):
    m = IDENTIFICADOR.match(texto)
    return (m[1], m[2].rstrip('.').replace('.', '')) if m else None


def separar_indice(segmentos: list[dict]) -> ResultadoParser:
    resultado = ResultadoParser(segmentos.copy(), [], 'ausente', [])
    textos = [normalizar(s['texto']) for s in segmentos]
    marcadores = [i for i, t in enumerate(textos) if t in MARCADORES]
    if not marcadores:
        return resultado

    resultado = resultado._replace(estado_indice='indeterminado')
    if len(marcadores) != 1:
        resultado.advertencias.append(
            'Múltiples marcadores de índice; contenido conservado.'
        )
        return resultado

    inicio = marcadores[0]
    previos = textos[:inicio]
    ids = {clave_identificador(t) for t in previos} - {None}
    nombres = {t for t in previos if NOMBRE.match(t) and len(t) <= 200}

    referencia = re.compile(
        r'ART(?:ICULOS?|S\.?)?\.?\s*\d+[°º]?(?:\s+(?:BIS|TER))?'
        r'(?:\s+(?:A|AL)\s+\d+[°º]?)?\.?'
    )
    texto_ordenado = re.compile(
        r'\(?\s*(?:T\.?\s*O\.?|TEXTO ORDENADO)\s+\d{4}'
        r'(?:\s+ACTUALIZADO)?\s*\)?'
    )

    def posible_articulo(i):
        return bool(ARTICULO.match(textos[i])) and not (
            segmentos[i]['en_tabla'] and referencia.fullmatch(textos[i])
        )

    def enlace_antecedentes(i):
        s = segmentos[i]
        return (
            textos[i] == 'VER ANTECEDENTES NORMATIVOS'
            and not s['en_tabla']
            and any(e['href'].startswith('#') for e in s['enlaces'])
        )

    candidatos = []
    for i in range(inicio + 1, len(textos)):
        t = textos[i]
        if t not in nombres and clave_identificador(t) not in ids:
            continue
        if segmentos[i]['en_tabla']:
            continue
        intervalo = segmentos[inicio + 1:i]
        if not intervalo or any(
            posible_articulo(j) for j in range(inicio + 1, i)
        ):
            continue
        evidencia = sum(
            bool(ROTULO.match(normalizar(s['texto'])))
            or any(e['href'].startswith('#') for e in s['enlaces'])
            for s in intervalo
        )
        if evidencia < 2:
            continue
        if not any(posible_articulo(j) for j in range(i + 1, len(textos))):
            continue
        candidatos.append(i)

    grupos = []
    for i in candidatos:
        if grupos and all(
            texto_ordenado.fullmatch(textos[j])
            and not segmentos[j]['en_tabla']
            and not segmentos[j]['enlaces']
            for j in range(grupos[-1][-1] + 1, i)
        ):
            grupos[-1].append(i)
        else:
            grupos.append([i])

    if len(grupos) != 1:
        resultado.advertencias.append(
            'No se pudo delimitar el índice con seguridad; contenido conservado.'
        )
        return resultado

    fin = grupos[0][0]
    while fin > inicio + 1 and enlace_antecedentes(fin - 1):
        fin -= 1

    repetidos = {textos[i] for i in grupos[0]}
    corte = inicio
    while (
        corte > 0
        and textos[corte - 1] in repetidos
        and not segmentos[corte - 1]['anclas']
        and not segmentos[corte - 1]['enlaces']
    ):
        corte -= 1

    return ResultadoParser(
        cuerpo=segmentos[:corte] + segmentos[fin:],
        indice=segmentos[corte:fin],
        estado_indice='separado',
        advertencias=[],
    )


def extraer_contenido(soup: BeautifulSoup) -> ResultadoParser:
    raiz = soup.body if soup.body is not None else soup
    return separar_indice(extraer_segmentos(raiz))
