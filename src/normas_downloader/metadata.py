from datetime import date

import yaml


def solicitar_metadatos(url: str) -> dict:
    """Solicita al usuario los metadatos de la norma."""

    print("\nINGRESO DE METADATOS")
    print("Dejá en blanco los datos que desconozcas.\n")

    metadatos = {
        "titulo": input("Título: ").strip() or None,
        "tipo": input("Tipo de norma: ").strip() or None,
        "numero": input("Número: ").strip() or None,
        "fecha_sancion": input("Fecha de sanción: ").strip() or None,
        "fecha_promulgacion": input("Fecha de promulgación: ").strip() or None,
        "fecha_publicacion": input("Fecha de publicación: ").strip() or None,
        "fecha_vigencia": input("Fecha de vigencia: ").strip() or None,
        "jurisdiccion": "Argentina - Nacional",
        "fuente": "InfoLEG",
        "url": url,
        "fecha_descarga": date.today().isoformat()
    }

    return metadatos


def generar_frontmatter(metadatos: dict) -> str:
    """Convierte los metadatos en propiedades YAML."""

    contenido = yaml.safe_dump(
        metadatos,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False
    )

    return f"---\n{contenido}---\n\n"