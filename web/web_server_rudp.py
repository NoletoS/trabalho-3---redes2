"""
Servidor HTTP/1.1 sobre R-UDP.
Reaproveita a camada de confiabilidade R-UDP (rudp/protocol.py) para
receber requisições HTTP e responder com páginas estáticas.

Uso:
    python web/web_server_rudp.py <cenario> <execucao>
"""

import socket
import os
import sys
import time
import csv

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from rudp.protocol import (
    make_ack, recv_packet, config_socket,
    TYPE_DATA, TIMEOUT
)
from web.http_utils import parse_http_request, serve_file

HOST = '0.0.0.0'
PORT = 5002   # mesma porta do R-UDP anterior
WWW_ROOT = os.path.join(os.path.dirname(__file__), 'www')
LOGS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')


# Log é salvo exclusivamente pelo web_client.py para evitar duplicação


def start_server(scenario='A', run=1):
    """Inicia o servidor HTTP sobre R-UDP."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    config_socket(sock)
    sock.bind((HOST, PORT))
    sock.settimeout(TIMEOUT * 3)

    print(f'Servidor HTTP/R-UDP ouvindo em {HOST}:{PORT} (cenário {scenario})')

    # ─── Receber requisição HTTP ──────────────────────────────
    request_data = b''
    expected_seq = 0
    addr = None

    while True:
        result = recv_packet(sock)
        if result is None:
            if addr:
                # Timeout: reenvia ACK do último
                sock.sendto(make_ack(expected_seq - 1), addr)
            continue

        pkt_type, seq_num, payload, addr = result
        if pkt_type == TYPE_DATA and seq_num == expected_seq:
            request_data += payload
            sock.sendto(make_ack(seq_num), addr)
            expected_seq += 1

            # Verifica se a requisição HTTP está completa
            if b'\r\n\r\n' in request_data or (len(payload) == 0 and seq_num > 0):
                break
        elif pkt_type == TYPE_DATA and seq_num < expected_seq:
            sock.sendto(make_ack(seq_num), addr)

    print(f'\nRequisição HTTP recebida ({len(request_data)} bytes)')

    # ─── Processar requisição ─────────────────────────────────
    parsed = parse_http_request(request_data)
    if parsed is None:
        from web.http_utils import make_http_response_404
        response = make_http_response_404()
        path = '/'
        file_size = len(response)
    else:
        method, path, headers = parsed
        if method != 'GET':
            from web.http_utils import make_http_response
            body = b'<h1>405 Method Not Allowed</h1>'
            response = make_http_response(405, 'Method Not Allowed', body)
            file_size = len(response)
        else:
            if path == '/':
                path = '/index.html'
            print(f'  GET {path}')
            response = serve_file(path, WWW_ROOT)
            file_size = len(response)

    # ─── Enviar resposta via R-UDP ────────────────────────────
    seq_num = 0
    total_retransmissions = 0
    bytes_sent = 0
    start_time = time.time()

    from rudp.protocol import make_packet, send_with_retry, flush_buffer, MAX_PAYLOAD_SIZE

    # Metadados
    filename = os.path.basename(path)
    meta = f'{filename}|{file_size}'
    meta_packet = make_packet(0, meta.encode())
    flush_buffer(sock)

    retries = send_with_retry(sock, meta_packet, addr, 0)
    if retries == -1:
        print('Erro: falha ao enviar metadados')
        sock.close()
        return
    total_retransmissions += retries

    flush_buffer(sock)

    # Dados da resposta
    seq_num = 1
    bytes_sent = 0

    while bytes_sent < file_size:
        chunk = response[bytes_sent:bytes_sent + MAX_PAYLOAD_SIZE]
        packet = make_packet(seq_num, chunk)
        retries = send_with_retry(sock, packet, addr, seq_num)
        if retries == -1:
            print(f'Erro: falha ao enviar pacote {seq_num}')
            sock.close()
            return
        total_retransmissions += retries
        bytes_sent += len(chunk)

        progress = int(50 * bytes_sent / file_size)
        bar = '[' + '#' * progress + '.' * (50 - progress) + ']'
        print(f'\r{bar} {bytes_sent}/{file_size} bytes | retrans: {total_retransmissions}',
              end='', flush=True)
        seq_num += 1

    end_time = time.time()
    print()

    transfer_time = end_time - start_time
    throughput = (file_size * 8) / transfer_time if transfer_time > 0 else 0

    print(f'Resposta HTTP enviada ({file_size} bytes)')
    print(f'Tempo: {transfer_time:.4f}s | Throughput: {throughput:.2f} bps')
    print(f'Retransmissões: {total_retransmissions}')

    # ─── Enviar total de retransmissões para o cliente ────────
    retrans_meta = f'RETRANS|{total_retransmissions}'
    retrans_packet = make_packet(seq_num, retrans_meta.encode())
    flush_buffer(sock)
    send_with_retry(sock, retrans_packet, addr, seq_num)

    sock.close()


if __name__ == '__main__':
    scenario = sys.argv[1] if len(sys.argv) > 1 else 'A'
    run = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    start_server(scenario, run)
