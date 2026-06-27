"""
Utilitários HTTP/1.1 simplificado.

Funções para criar e interpretar requisições e respostas HTTP.
"""

import os
import hashlib

# Cabeçalho de autenticação personalizado (mesmo do R-UDP)
MATRICULA = '20239026543'
NOME = 'ghabriel'
AUTH_STRING = MATRICULA + NOME
AUTH_HASH = hashlib.sha256(AUTH_STRING.encode()).hexdigest()

# Tipos MIME para extensões comuns
MIME_TYPES = {
    '.html': 'text/html',
    '.htm': 'text/html',
    '.css': 'text/css',
    '.js': 'application/javascript',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
    '.svg': 'image/svg+xml',
    '.txt': 'text/plain',
    '.pdf': 'application/pdf',
    '.json': 'application/json',
    '.bin': 'application/octet-stream',
}


def get_mime_type(path):
    """Retorna o Content-Type baseado na extensão do arquivo."""
    _, ext = os.path.splitext(path)
    return MIME_TYPES.get(ext.lower(), 'application/octet-stream')


def parse_http_request(data):
    """
    Analisa uma requisição HTTP GET e retorna (metodo, path, headers_dict).
    Retorna None se não for uma requisição GET válida.
    """
    try:
        text = data.decode('utf-8', errors='replace')
    except Exception:
        return None

    lines = text.split('\r\n')
    if not lines:
        return None

    request_line = lines[0].strip()
    parts = request_line.split(' ')
    if len(parts) < 2:
        return None

    method = parts[0].upper()
    path = parts[1]

    headers = {}
    for line in lines[1:]:
        line = line.strip()
        if ':' in line:
            key, value = line.split(':', 1)
            headers[key.strip().lower()] = value.strip()

    return method, path, headers


def make_http_response(status_code, status_text, body, content_type=None):
    """
    Cria uma resposta HTTP/1.1 completa como bytes.

    Args:
        status_code: int (200, 404, etc.)
        status_text: str ("OK", "Not Found", etc.)
        body: bytes com o conteúdo do corpo
        content_type: str do Content-Type (auto-detect se None)

    Returns:
        bytes: resposta HTTP completa
    """
    if content_type is None:
        content_type = 'text/html'

    header_lines = [
        f'HTTP/1.1 {status_code} {status_text}',
        f'Content-Type: {content_type}',
        f'Content-Length: {len(body)}',
        f'X-Custom-Auth: {AUTH_HASH}',
        'Connection: close',
        '',
        '',
    ]
    return '\r\n'.join(header_lines).encode() + body


def make_http_response_200(body, content_type=None):
    """Cria resposta HTTP 200 OK."""
    return make_http_response(200, 'OK', body, content_type)


def make_http_response_404():
    """Cria resposta HTTP 404 Not Found com página HTML."""
    body = (
        '<!DOCTYPE html>'
        '<html><head><title>404 Not Found</title></head>'
        '<body>'
        '<h1>404 - Not Found</h1>'
        '<p>O arquivo solicitado não foi encontrado neste servidor.</p>'
        '<hr><p><small>Mini Servidor HTTP - Redes de Computadores II</small></p>'
        '</body></html>'
    ).encode()
    return make_http_response(404, 'Not Found', body, 'text/html')


def serve_file(filepath, www_root):
    """
    Tenta servir um arquivo da pasta www/.

    Args:
        filepath: caminho do arquivo requisitado (ex: /index.html)
        www_root: diretório raiz da pasta www

    Returns:
        bytes: resposta HTTP completa (200 ou 404)
    """
    # Segurança: impede path traversal
    safe_path = os.path.normpath(filepath.lstrip('/'))
    full_path = os.path.join(www_root, safe_path)

    # Garante que está dentro da www_root
    if not os.path.realpath(full_path).startswith(os.path.realpath(www_root)):
        return make_http_response_404()

    if not os.path.isfile(full_path):
        return make_http_response_404()

    try:
        with open(full_path, 'rb') as f:
            body = f.read()
        content_type = get_mime_type(full_path)
        return make_http_response_200(body, content_type)
    except IOError:
        return make_http_response_404()
