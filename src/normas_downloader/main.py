
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse

from normas_downloader.converter import generar_markdown
from normas_downloader.downloader import descargar_html
from normas_downloader.metadata import (
    completar_metadata,
    detectar_advertencias_metadata,
    extraer_metadata,
    generar_frontmatter,
)
from normas_downloader.parser import (
    extraer_contenido,
    parsear_html,
)

OUTPUT_DIR = Path("data/processed")


def validar_url(url: str) -> bool:
    """Comprueba que la URL sea válida y utilice HTTP."""

    try:
        resultado = urlparse(url)

        return (
            resultado.scheme in ("http", "https")
            and bool(resultado.hostname)
        )

    except ValueError:
        return False


def confirmar(mensaje: str) -> bool:
    """Solicita una confirmación al usuario."""

    respuesta = input(f"{mensaje} [s/N]: ")
    return respuesta.strip().lower() in ("s", "si", "sí")


def mostrar_metadata(metadata: dict) -> None:
    """Presenta los metadatos básicos en la terminal."""

    print("\nMetadatos de la norma")
    print("-" * 50)

    for campo in ("tipo", "numero", "denominacion"):

        valor = metadata.get(campo) or "No identificado"

        print(f"{campo.capitalize()}: {valor}")


def editar_metadata(metadata: dict) -> dict:
    """Permite modificar los metadatos detectados."""

    metadata_editada = metadata.copy()

    print("\nPresione Enter para conservar el valor actual.")

    for campo in ("tipo", "numero", "denominacion"):

        actual = metadata_editada.get(campo) or ""

        nuevo = input(
            f"{campo.capitalize()} [{actual}]: "
        ).strip()

        if nuevo:
            metadata_editada[campo] = nuevo

    return metadata_editada


def mostrar_advertencias(advertencias: list[str]) -> None:
    """Presenta las advertencias del procesamiento."""

    for advertencia in advertencias:
        print(f"\nADVERTENCIA: {advertencia}")


def proponer_nombre(metadata: dict) -> str:
    """Construye un nombre de archivo a partir de la norma."""

    tipo = metadata.get("tipo")
    numero = metadata.get("numero")
    denominacion = metadata.get("denominacion")

    if tipo and numero:
        nombre = f"{tipo}_{numero}"

    elif denominacion:
        nombre = denominacion

    else:
        nombre = "norma"

    nombre = nombre.lower()

    nombre = re.sub(
        r"[^\w-]+",
        "_",
        nombre,
    ).strip("_")

    return f"{nombre or 'norma'}.md"


def solicitar_ruta(metadata: dict) -> Path | None:
    """Solicita el nombre y comprueba si el archivo existe."""

    sugerido = proponer_nombre(metadata)

    while True:

        nombre = input(
            f"\nNombre del archivo [{sugerido}]: "
        ).strip()

        nombre = nombre or sugerido

        if (
            nombre in (".", "..")
            or "/" in nombre
            or "\\" in nombre
        ):
            print("Ingrese solamente un nombre de archivo.")
            continue

        if not nombre.lower().endswith(".md"):
            nombre += ".md"

        ruta = OUTPUT_DIR / nombre

        if ruta.exists():

            print(f"\nEl archivo {nombre} ya existe.")

            if confirmar("¿Desea sobrescribirlo?"):
                return ruta

            if not confirmar("¿Desea elegir otro nombre?"):
                return None

            continue

        return ruta


def main() -> int:

    print("\nNORMAS DOWNLOADER")
    print("Conversor de normas de InfoLEG a Markdown\n")

    try:

        # 1. Solicitar y validar URL

        url = input("URL de InfoLEG: ").strip()

        if not validar_url(url):
            print("ERROR: La URL ingresada no es válida.")
            return 1

        # 2. Descargar HTML

        print("\nDescargando documento...")
        html = descargar_html(url)

        # 3. Procesar HTML

        print("Procesando documento...")

        soup = parsear_html(html)
        resultado = extraer_contenido(soup)

        if not resultado.cuerpo:
            print("ERROR: No se encontró contenido.")
            return 1

        # 4. Extraer metadatos

        metadata = extraer_metadata(resultado.cuerpo)

        advertencias_metadata = detectar_advertencias_metadata(
            resultado.cuerpo,
            metadata,
        )

        advertencias = (
            resultado.advertencias
            + advertencias_metadata
        )

        mostrar_metadata(metadata)
        mostrar_advertencias(advertencias)

        # 5. Confirmar o modificar metadatos

        if confirmar("\n¿Desea modificar los metadatos?"):

            metadata = editar_metadata(metadata)
            mostrar_metadata(metadata)

        # 6. Completar metadatos técnicos

        metadata = completar_metadata(
            metadata=metadata,
            url=url,
            estado_indice=resultado.estado_indice,
            advertencias=advertencias,
        )

        # 7. Generar Markdown

        print("\nGenerando Markdown...")

        markdown = generar_markdown(resultado.cuerpo)
        frontmatter = generar_frontmatter(metadata)

        markdown_final = frontmatter + markdown

        # 8. Solicitar nombre y guardar archivo

        ruta = solicitar_ruta(metadata)

        if ruta is None:
            print("\nOperación cancelada.")
            return 0

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        ruta.write_text(
            markdown_final,
            encoding="utf-8",
        )

        # 9. Informar resultado

        print("\nConversión finalizada.")
        print(f"Archivo guardado en: {ruta.resolve()}")

        print(
            "\nADVERTENCIA: La conversión utiliza reglas "
            "heurísticas para interpretar la estructura "
            "del documento original. Pueden existir "
            "diferencias de formato, jerarquía y "
            "organización respecto de la fuente. "
            "Se recomienda revisar el archivo generado "
            "y cotejar su contenido con el texto oficial "
            "antes de utilizarlo."
        )

        return 0

    except HTTPError as error:

        print(f"\nERROR HTTP: {error.code} - {error.reason}")
        return 1

    except URLError as error:

        print(f"\nERROR de conexión: {error.reason}")
        return 1

    except TimeoutError:

        print("\nERROR: Tiempo de espera agotado.")
        return 1

    except OSError as error:

        print(f"\nERROR de entrada/salida: {error}")
        return 1

    except (KeyboardInterrupt, EOFError):

        print("\nOperación cancelada por el usuario.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
