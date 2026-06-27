"""
Servidor HTTP/1.1 sobre TCP nativo.
Escuta na porta 8080, aceita requisições GET e serve arquivos da pasta www/.

Uso:
    python web/web_server_tcp.py <cenario> <num_execucoes>
"""

import socket
import os
import sys
import time
import csv

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from web.http_utils import parse_http_request, serve_file

HOST = '0.0.0.0'
PORT = 8080
BUFFER_SIZE = 4096
WWW_ROOT = os.path.join(os.path.dirname(__file__), 'www')
LOGS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')


def start_server(scenario='A', runs=1):
    """Inicia o servidor HTTP/TCP."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)

    print(f'Servidor HTTP/TCP ouvindo em {HOST}:{PORT} (cenário {scenario})')
    print(f'Pasta www: {WWW_ROOT}')

    completed = 0
    while completed < runs:
        try:
            conn, addr = server.accept()
        except KeyboardInterrupt:
            break

        print(f'Cliente conectado: {addr}')

        try:
            conn.settimeout(30)
            data = b''
            while True:
                chunk = conn.recv(BUFFER_SIZE)
                if not chunk:
                    break
                data += chunk
                if b'\r\n\r\n' in data:
                    break

            if not data:
                conn.close()
                continue

            response_bytes = handle_request(data)
            conn.sendall(response_bytes)
        except (socket.timeout, ConnectionError, OSError) as e:
            print(f'  Erro na conexão: {e}')
        finally:
            conn.close()
            completed += 1

    server.close()
    print('Servidor HTTP/TCP encerrado.')


def handle_request(data):
    """Processa uma requisição HTTP e retorna a resposta."""
    parsed = parse_http_request(data)
    if parsed is None:
        from web.http_utils import make_http_response_404
        return make_http_response_404()

    method, path, headers = parsed

    if method != 'GET':
        from web.http_utils import make_http_response
        body = b'<h1>405 Method Not Allowed</h1><p>Use GET.</p>'
        return make_http_response(405, 'Method Not Allowed', body)

    # Serve o arquivo
    if path == '/':
        path = '/index.html'

    print(f'  GET {path}')
    return serve_file(path, WWW_ROOT)


if __name__ == '__main__':
    scenario = sys.argv[1] if len(sys.argv) > 1 else 'A'
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    start_server(scenario, runs)
