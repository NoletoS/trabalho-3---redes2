"""
Cliente Web que consulta o DNS e depois baixa uma página via HTTP (TCP ou R-UDP).

Fluxo:
    1. Consulta DNS para resolver o nome do servidor web
    2. Faz requisição HTTP GET via TCP ou R-UDP
    3. Salva a resposta e registra métricas

Uso:
    python web/web_client.py <tcp|rudp> <dominio> <caminho> <cenario> <execucao> [dns_server]
"""

import socket
import os
import sys
import time
import csv

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from dns.dns_client import resolve as dns_resolve, DNS_PORT
from web.http_utils import AUTH_HASH
from rudp.protocol import (
    make_packet, send_with_retry, config_socket, flush_buffer,
    recv_packet, make_ack, TYPE_DATA, TIMEOUT, MAX_PAYLOAD_SIZE
)

DNS_SERVER = '172.20.0.4'  # IP do container dnsserver
WEB_PORT_TCP = 8080
WEB_PORT_RUDP = 5002
BUFFER_SIZE = 4096
LOGS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
DOWNLOADS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'downloads')


def save_log(protocol, scenario, run, filename, file_size,
             tempo_dns_ms, tempo_http_ms, tempo_total_ms,
             throughput_bps, status_http, retransmissoes, erros):
    """Salva resultado no CSV."""
    os.makedirs(LOGS_DIR, exist_ok=True)
    log_file = os.path.join(LOGS_DIR, 'resultados_http.csv')
    file_exists = os.path.isfile(log_file)

    with open(log_file, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow([
                'protocolo', 'cenario', 'arquivo', 'tamanho_bytes',
                'execucao', 'tempo_dns_ms', 'tempo_http_ms', 'tempo_total_ms',
                'throughput_bps', 'status_http', 'retransmissoes', 'erros'
            ])
        writer.writerow([
            protocol, scenario, filename, file_size,
            run, f'{tempo_dns_ms:.2f}', f'{tempo_http_ms:.2f}', f'{tempo_total_ms:.2f}',
            f'{throughput_bps:.2f}', status_http, retransmissoes, erros
        ])


def http_get_tcp(server_ip, path, scenario, run):
    """
    Faz requisição HTTP GET via TCP.
    Retorna (status_code, body, tempo_ms, throughput_bps, erros).
    """
    if path == '/':
        path = '/index.html'

    request = (
        f'GET {path} HTTP/1.1\r\n'
        f'Host: web.local\r\n'
        f'X-Custom-Auth: {AUTH_HASH}\r\n'
        f'Connection: close\r\n'
        f'\r\n'
    ).encode()

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(120)

    start = time.time()
    try:
        client.connect((server_ip, WEB_PORT_TCP))
        client.sendall(request)

        response = b''
        while True:
            chunk = client.recv(BUFFER_SIZE)
            if not chunk:
                break
            response += chunk
    except (socket.timeout, ConnectionError, OSError) as e:
        client.close()
        return 0, b'', (time.time() - start) * 1000, 0, 1
    finally:
        client.close()

    elapsed_ms = (time.time() - start) * 1000

    # Parse response
    status_code = 0
    body_start = response.find(b'\r\n\r\n')
    if body_start >= 0:
        header_part = response[:body_start].decode(errors='replace')
        body = response[body_start + 4:]
        # Extrair status code
        status_line = header_part.split('\r\n')[0]
        parts = status_line.split(' ')
        if len(parts) >= 2:
            try:
                status_code = int(parts[1])
            except ValueError:
                status_code = 0
    else:
        body = response

    file_size = len(body)
    throughput = (file_size * 8) / (elapsed_ms / 1000) if elapsed_ms > 0 else 0

    return status_code, body, elapsed_ms, throughput, 0


def http_get_rudp(server_ip, path, scenario, run):
    """
    Faz requisição HTTP GET via R-UDP.
    Reaproveita a camada de confiabilidade R-UDP.

    Retorna (status_code, body, tempo_ms, throughput_bps, retransmissoes, erros).
    """
    if path == '/':
        path = '/index.html'

    request = (
        f'GET {path} HTTP/1.1\r\n'
        f'Host: web.local\r\n'
        f'X-Custom-Auth: {AUTH_HASH}\r\n'
        f'Connection: close\r\n'
        f'\r\n'
    ).encode()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    config_socket(sock)
    sock.settimeout(TIMEOUT * 2)

    addr = (server_ip, WEB_PORT_RUDP)
    total_retransmissions = 0
    errors = 0
    start = time.time()

    # ─── Enviar requisição HTTP via R-UDP ─────────────
    seq_num = 0
    bytes_sent = 0
    request_len = len(request)

    while bytes_sent < request_len:
        chunk = request[bytes_sent:bytes_sent + MAX_PAYLOAD_SIZE]
        packet = make_packet(seq_num, chunk)
        retries = send_with_retry(sock, packet, addr, seq_num)
        if retries == -1:
            print(f'  Erro: falha ao enviar pacote req {seq_num}')
            errors += 1
            sock.close()
            return 0, b'', (time.time() - start) * 1000, 0, total_retransmissions, errors
        total_retransmissions += retries
        bytes_sent += len(chunk)
        seq_num += 1

    # ─── Receber resposta via R-UDP ───────────────────
    # Primeiro: metadados
    flush_buffer(sock)
    filename_recv = ''
    file_size = 0
    received_meta = False

    while not received_meta:
        result = recv_packet(sock)
        if result is None:
            continue
        pkt_type, meta_seq, payload, resp_addr = result
        if pkt_type == TYPE_DATA and meta_seq == 0:
            meta = payload.decode(errors='ignore')
            if '|' in meta:
                filename_recv, file_size_str = meta.split('|', 1)
                file_size = int(file_size_str)
                received_meta = True
                sock.sendto(make_ack(0), resp_addr)

    # Dados
    flush_buffer(sock)
    response = b''
    expected_seq = 1

    while len(response) < file_size:
        result = recv_packet(sock)
        if result is None:
            sock.sendto(make_ack(expected_seq - 1), resp_addr)
            total_retransmissions += 1
            continue

        pkt_type, seq_num, payload, resp_addr = result
        if pkt_type == TYPE_DATA and seq_num == expected_seq:
            response += payload
            sock.sendto(make_ack(seq_num), resp_addr)
            expected_seq += 1
        elif pkt_type == TYPE_DATA and seq_num < expected_seq:
            sock.sendto(make_ack(seq_num), resp_addr)

    # ─── Receber total de retransmissões do servidor ─────────
    sock.settimeout(1.0)  # timeout mais curto p/ não travar
    for _ in range(10):
        result = recv_packet(sock)
        if result is None:
            continue
        pkt_type, ret_seq, ret_payload, _ = result
        if pkt_type == TYPE_DATA and ret_payload.startswith(b'RETRANS|'):
            try:
                server_retrans = int(ret_payload.split(b'|')[1])
                total_retransmissions += server_retrans
            except (ValueError, IndexError):
                pass
            sock.sendto(make_ack(ret_seq), resp_addr)
            break
        # Dar ACK pra qualquer outro pacote perdido
        sock.sendto(make_ack(ret_seq), resp_addr)

    elapsed_ms = (time.time() - start) * 1000

    # Analisar resposta HTTP
    status_code = 0
    body = response
    body_start = response.find(b'\r\n\r\n')
    if body_start >= 0:
        header_part = response[:body_start].decode(errors='replace')
        body = response[body_start + 4:]
        status_line = header_part.split('\r\n')[0]
        parts = status_line.split(' ')
        if len(parts) >= 2:
            try:
                status_code = int(parts[1])
            except ValueError:
                status_code = 0

    sock.close()

    body_size = len(body)
    http_time = elapsed_ms
    throughput = (body_size * 8) / (max(http_time, 1) / 1000) if http_time > 0 else 0

    return status_code, body, elapsed_ms, throughput, total_retransmissions, errors


def main():
    if len(sys.argv) < 5:
        print('Uso: python web/web_client.py <tcp|rudp> <dominio> <caminho> <cenario> <execucao> [dns_server]')
        print('Exemplos:')
        print('  python web/web_client.py tcp web.local /index.html A 1')
        print('  python web/web_client.py rudp web.local /arquivo_100kb.html A 1')
        sys.exit(1)

    mode = sys.argv[1].lower()
    domain = sys.argv[2]
    path = sys.argv[3]
    scenario = sys.argv[4]
    run = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    dns_server = sys.argv[6] if len(sys.argv) > 6 else DNS_SERVER

    # ─── Passo 1: Resolver DNS ────────────────────────────────
    print(f'\n[Passo 1] Resolvendo DNS: {domain} -> {dns_server}:{DNS_PORT}')
    dns_start = time.time()
    server_ip, dns_time_ms, dns_errors = dns_resolve(dns_server, domain)
    dns_total_ms = (time.time() - dns_start) * 1000

    if server_ip is None:
        print(f'ERRO: Não foi possível resolver {domain}')
        save_log(mode.upper(), scenario, run, path.split('/')[-1], 0,
                 dns_total_ms, 0, dns_total_ms, 0, 0, 0, 1)
        sys.exit(1)

    print(f'  {domain} -> {server_ip} ({dns_total_ms:.2f} ms)')

    # ─── Passo 2: Requisição HTTP ─────────────────────────────
    print(f'\n[Passo 2] HTTP GET {path} via {mode.upper()}')

    os.makedirs(DOWNLOADS_DIR, exist_ok=True)

    if mode == 'tcp':
        status_code, body, http_ms, throughput, errors = http_get_tcp(
            server_ip, path, scenario, run
        )
        retransmissions = 0
    elif mode == 'rudp':
        status_code, body, http_ms, throughput, retransmissions, errors = http_get_rudp(
            server_ip, path, scenario, run
        )
    else:
        print(f'Modo inválido: {mode}. Use tcp ou rudp.')
        sys.exit(1)

    total_ms = dns_total_ms + http_ms

    print(f'\n  Status: {status_code}')
    print(f'  Tamanho: {len(body)} bytes')
    print(f'  DNS: {dns_total_ms:.2f} ms')
    print(f'  HTTP: {http_ms:.2f} ms')
    print(f'  Total: {total_ms:.2f} ms')
    print(f'  Throughput: {throughput:.2f} bps')
    if mode == 'rudp':
        print(f'  Retransmissões: {retransmissions}')

    # Salvar arquivo baixado
    filename = path.split('/')[-1]
    if filename:
        download_path = os.path.join(DOWNLOADS_DIR, f'{run:02d}_{filename}')
        with open(download_path, 'wb') as f:
            f.write(body)
        print(f'  Salvo em: {download_path}')

    # Registrar métricas
    save_log(mode.upper(), scenario, run, path.split('/')[-1], len(body),
             dns_total_ms, http_ms, total_ms, throughput,
             status_code, retransmissions, errors)

    print(f'\n--- Concluído ---')


if __name__ == '__main__':
    main()
