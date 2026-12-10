from urllib.error import HTTPError, URLError

import pytest
import yaml

from normas_downloader.main import (
    confirmar, editar_metadata, main, proponer_nombre,
    solicitar_ruta, validar_url,
)


@pytest.mark.parametrize('url, esperado', [
    ('https://example.com/norma.htm', True),
    ('http://example.com/norma.htm', True),
    ('ftp://example.com/norma.htm', False),
    ('example.com/norma.htm', False), ('https://', False),
    ('esto no es una url', False), ('', False), ('https://[', False),
])
def test_validar_url(url, esperado):
    assert validar_url(url) == esperado


@pytest.mark.parametrize('metadata, esperado', [
    ({'tipo': 'ley', 'numero': '24522'}, 'ley_24522.md'),
    ({'tipo': 'decreto', 'numero': '600/2021'}, 'decreto_600_2021.md'),
    ({'denominacion': 'Código Penal'}, 'código_penal.md'),
    ({}, 'norma.md'), ({'denominacion': '!!!'}, 'norma.md'),
])
def test_proponer_nombre(metadata, esperado):
    assert proponer_nombre(metadata) == esperado


@pytest.mark.parametrize('respuesta, esperado', [
    ('s', True), ('S', True), ('si', True), ('sí', True),
    ('  SÍ  ', True), ('n', False), ('no', False), ('', False),
])
def test_confirmar(monkeypatch, respuesta, esperado):
    monkeypatch.setattr('builtins.input', lambda mensaje: respuesta)
    assert confirmar('¿Desea continuar?') == esperado


def entradas(monkeypatch, respuestas):
    valores = iter(respuestas)
    monkeypatch.setattr('builtins.input', lambda mensaje: next(valores))


def test_editar_metadata(monkeypatch):
    original = {'tipo': 'decreto', 'numero': '2135',
                'denominacion': 'Código Electoral Nacional'}
    entradas(monkeypatch, ['ley', '19945', ''])
    assert editar_metadata(original) == {**original, 'tipo': 'ley',
                                        'numero': '19945'}
    assert original['tipo'] == 'decreto'
    assert original['numero'] == '2135'


def test_solicitar_ruta(monkeypatch, tmp_path):
    monkeypatch.setattr('normas_downloader.main.OUTPUT_DIR', tmp_path)
    entradas(monkeypatch, [''])
    assert solicitar_ruta({'tipo': 'ley', 'numero': '24522'}) == (
        tmp_path / 'ley_24522.md')


def test_solicitar_ruta_sin_extension(monkeypatch, tmp_path):
    monkeypatch.setattr('normas_downloader.main.OUTPUT_DIR', tmp_path)
    entradas(monkeypatch, ['mi_norma'])
    assert solicitar_ruta({}) == tmp_path / 'mi_norma.md'


@pytest.mark.parametrize('respuestas, esperado', [
    (['', 's'], 'norma.md'),
    (['', 'n', 's', 'otra_norma'], 'otra_norma.md'),
    (['', 'n', 'n'], None),
])
def test_proteccion_sobrescritura(monkeypatch, tmp_path, respuestas, esperado):
    archivo = tmp_path / 'norma.md'
    archivo.write_text('Contenido original', encoding='utf-8')
    monkeypatch.setattr('normas_downloader.main.OUTPUT_DIR', tmp_path)
    entradas(monkeypatch, respuestas)
    assert solicitar_ruta({}) == (tmp_path / esperado if esperado else None)
    assert archivo.read_text(encoding='utf-8') == 'Contenido original'


@pytest.mark.parametrize('nombre', ['.', '..', '../norma.md',
                                    'carpeta/norma.md', 'carpeta\\norma.md'])
def test_nombre_invalido(monkeypatch, tmp_path, nombre):
    monkeypatch.setattr('normas_downloader.main.OUTPUT_DIR', tmp_path)
    entradas(monkeypatch, [nombre, 'norma_valida'])
    assert solicitar_ruta({}) == tmp_path / 'norma_valida.md'


@pytest.fixture
def html_norma():
    return '''<html><head><meta charset="utf-8"></head><body>
    <p align="center"><b>LEY DE PRUEBA</b></p>
    <p align="center">LEY 12345</p>
    <p align="center"><b>TÍTULO I</b></p>
    <p align="center">Disposiciones generales</p>
    <p>Artículo 1.- Objeto de la ley.</p>
    <p>Artículo 2.- Ámbito de aplicación.</p>
    </body></html>'''.encode('utf-8')


def test_main_exitoso(monkeypatch, tmp_path, capsys, html_norma):
    destino = tmp_path / 'processed'
    monkeypatch.setattr('normas_downloader.main.OUTPUT_DIR', destino)
    monkeypatch.setattr('normas_downloader.main.descargar_html',
                        lambda url: html_norma)
    entradas(monkeypatch, ['https://example.com/norma.htm', 'n', ''])
    assert main() == 0
    contenido = (destino / 'ley_12345.md').read_text(encoding='utf-8')
    _, frontmatter, cuerpo = contenido.split('---', 2)
    metadata = yaml.safe_load(frontmatter)
    assert metadata['tipo'] == 'ley'
    assert metadata['numero'] == '12345'
    assert metadata['denominacion'] == 'LEY DE PRUEBA'
    assert metadata['fuente'] == 'InfoLEG'
    assert metadata['estado_indice'] == 'ausente'
    assert '## TÍTULO I — Disposiciones generales' in cuerpo
    assert '**Artículo 1.-** Objeto de la ley.' in cuerpo
    assert '**Artículo 2.-** Ámbito de aplicación.' in cuerpo
    assert 'Conversión finalizada' in capsys.readouterr().out


def test_main_url_invalida(monkeypatch, capsys):
    entradas(monkeypatch, ['url incorrecta'])
    assert main() == 1
    assert 'La URL ingresada no es válida' in capsys.readouterr().out


@pytest.mark.parametrize('error, mensaje', [
    (URLError('Sin conexión'), 'ERROR de conexión'),
    (TimeoutError(), 'ERROR: Tiempo de espera agotado'),
    (HTTPError('https://example.com/norma.htm', 404, 'Not Found', None, None),
     'ERROR HTTP: 404'),
    (OSError('Error de entrada/salida'), 'ERROR de entrada/salida'),
])
def test_main_errores_descarga(monkeypatch, capsys, error, mensaje):
    entradas(monkeypatch, ['https://example.com/norma.htm'])
    def descarga_fallida(url):
        raise error
    monkeypatch.setattr('normas_downloader.main.descargar_html', descarga_fallida)
    assert main() == 1
    assert mensaje in capsys.readouterr().out


def test_main_documento_vacio(monkeypatch, capsys):
    entradas(monkeypatch, ['https://example.com/norma.htm'])
    monkeypatch.setattr('normas_downloader.main.descargar_html',
                        lambda url: b'<html><body></body></html>')
    assert main() == 1
    assert 'No se encontró contenido' in capsys.readouterr().out


@pytest.mark.parametrize('error', [KeyboardInterrupt, EOFError])
def test_main_interrupcion(monkeypatch, capsys, error):
    def interrumpir(mensaje):
        raise error
    monkeypatch.setattr('builtins.input', interrumpir)
    assert main() == 130
    assert 'Operación cancelada' in capsys.readouterr().out


def test_main_cancelacion(monkeypatch, tmp_path, html_norma):
    archivo = tmp_path / 'ley_12345.md'
    archivo.write_text('Original', encoding='utf-8')
    monkeypatch.setattr('normas_downloader.main.OUTPUT_DIR', tmp_path)
    monkeypatch.setattr('normas_downloader.main.descargar_html', lambda url: html_norma)
    entradas(monkeypatch, ['https://example.com/norma.htm', 'n', '', 'n', 'n'])
    assert main() == 0
    assert archivo.read_text(encoding='utf-8') == 'Original'
