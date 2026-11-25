from pathlib import Path

from normas_downloader.converter import generar_markdown
from normas_downloader.downloader import descargar_html
from normas_downloader.metadata import generar_frontmatter, solicitar_metadatos
from normas_downloader.parser import extraer_contenido, parsear_html


def main():

    print("\nNORMAS DOWNLOADER")
    print("Conversor de normas de InfoLEG a Markdown\n")

    # 1. Solicitar URL
    url = input("URL de InfoLEG: ").strip()

    # 2. Descargar HTML
    print("\nDescargando documento...")
    html = descargar_html(url)

    # 3. Procesar HTML
    print("Procesando documento...")
    soup = parsear_html(html)
    segmentos = extraer_contenido(soup)

    # 4. Convertir a Markdown
    print("Generando Markdown...")
    markdown = generar_markdown(segmentos)

    # 5. Incorporar metadatos
    metadatos = solicitar_metadatos(url)
    frontmatter = generar_frontmatter(metadatos)

    markdown_final = frontmatter + markdown

    # 6. Solicitar nombre del archivo
    nombre = input("\nNombre del archivo: ").strip()

    if not nombre:
        nombre = "norma"

    if not nombre.endswith(".md"):
        nombre += ".md"

    # 7. Guardar archivo
    carpeta = Path("data/processed")
    carpeta.mkdir(parents=True, exist_ok=True)

    ruta = carpeta / nombre

    ruta.write_text(markdown_final, encoding="utf-8")

    print("\nConversión finalizada.")
    print(f"Archivo guardado en: {ruta.resolve()}")


if __name__ == "__main__":
    main()