# Normas Downloader

Herramienta de línea de comandos en Python para descargar textos normativos de InfoLEG y convertirlos a Markdown con metadatos YAML. Pensada para facilitar la preparación de corpus jurídicos y su uso posterior en NLP y RAG.

**Versión:** 0.1.0

## Instalación

Requiere Python 3.13 o superior y [uv](https://docs.astral.sh/uv/). Desde la raíz del repositorio:

```bash
uv sync
uv run normas-downloader
```

## Uso

1. Pegue la URL del texto normativo (por ejemplo, `https://servicios.infoleg.gob.ar/infolegInternet/anexos/15000-19999/16546/texact.htm`).
2. Revise los metadatos y las advertencias; modifique los datos si corresponde.
3. Confirme o cambie el nombre del archivo. Si existe, el programa solicita autorización antes de sobrescribirlo.
4. Consulte el archivo UTF-8 en `data/processed/`, relativo al directorio de ejecución.

Ejemplo ilustrativo de salida:

```markdown
---
tipo: ley
numero: '11179'
denominacion: CODIGO PENAL DE LA NACION ARGENTINA
fuente: InfoLEG
url: https://servicios.infoleg.gob.ar/infolegInternet/anexos/15000-19999/16546/texact.htm
fecha_descarga: '2026-12-02'
version_conversor: 0.1.0
estado_indice: separado
advertencias: []
---
```

## Arquitectura

| Módulo | Responsabilidad |
| --- | --- |
| `downloader.py` | Descarga HTTP con urllib y devuelve bytes. |
| `parser.py` | Extrae segmentos HTML y separa el índice cuando es posible. |
| `converter.py` | Reconoce divisiones y artículos mediante reglas y genera Markdown. |
| `metadata.py` | Extrae metadatos y genera YAML. |
| `main.py` | Integra el flujo, la interacción y el manejo de errores. |

La versión funcional utiliza BeautifulSoup y PyYAML; no necesita modelos de lenguaje ni servicios de IA.

## Pruebas

```bash
uv run pytest -q
```

Las pruebas automatizadas utilizan entradas sintéticas, mocks HTTP y directorios temporales. No requieren acceso a InfoLEG durante su ejecución.

Durante el desarrollo se exploraron cinco normas: Código Electoral Nacional, Código Penal, CPCCN, Ley de Contrato de Trabajo y Ley General de Sociedades. La comparación entre segmentos extraídos y Markdown no detectó diferencias textuales inesperadas tras excluir los separadores añadidos deliberadamente. Esto no constituye una verificación independiente del HTML original ni una validación exhaustiva de la jerarquía normativa.

## Limitaciones

- La estructura HTML de InfoLEG es heterogénea. La interpretación es heurística y puede producir errores de formato, jerarquía o extracción.
- El índice se excluye del Markdown si se identifica con seguridad; si no puede delimitarse, se conserva el contenido y se informa una advertencia.
- Los metadatos pueden ser incompletos o ambiguos, especialmente en textos ordenados aprobados por otra norma.
- La validación de URL es básica: admite HTTP(S), no certifica que la fuente sea InfoLEG.
- Revise el resultado y cotéjelo con la fuente oficial antes de utilizarlo. No es una fuente jurídica oficial ni garantiza la vigencia normativa.

## Desarrollo y uso de IA

Proyecto de Facundo Lorenzo, desarrollado como ejercicio de programación y procesamiento de lenguaje natural aplicado al derecho. Se utilizó ChatGPT como asistente para discutir la arquitectura, generar y revisar código, diseñar pruebas y documentar el proyecto. El desarrollo incluyó experimentos con modelos locales que no forman parte del conversor funcional. La revisión y las decisiones finales sobre el código corresponden al autor.

## Licencia

MIT (véase `LICENSE`, una vez aprobada por el autor). La licencia se refiere al código del proyecto, no a los documentos descargados ni a contenidos de terceros.

## Uso responsable y condiciones legales

Normas Downloader es un proyecto independiente, de carácter educativo, que no posee vinculación institucional con InfoLEG ni con el Ministerio de Justicia de la Nación.

La herramienta está diseñada para la descarga individual de documentos normativos de acceso público, a solicitud del usuario, y no para la extracción masiva de bases de datos.

Su utilización debe respetar las condiciones de acceso al sitio de origen, las restricciones técnicas aplicables y la normativa vigente sobre acceso a la información pública y propiedad intelectual.

Los documentos generados identifican su fuente y la URL de origen mediante metadatos YAML.

La licencia MIT del proyecto comprende exclusivamente su código fuente y no pretende extenderse a los contenidos obtenidos de terceros.