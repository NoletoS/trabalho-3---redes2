"""
Cliente DNS simplificado.
Envia consulta UDP para o servidor DNS e retorna o IP resolvido.

Uso:
    python dns/dns_client.py <servidor_dns> <dominio> [porta]
"""

import socket
import sys
import time
import os

DNS_PORT = 5353
TIMEOUT = 2.0   # segundos
MAX_RETRIES = 3


def resolve(server, domain, port=DNS_PORT):
    """
    Resolve um nome de domínio via servidor DNS.
    Retorna (ip, tempo_ms, erros) ou (None, tempo_ms, 1) em caso de falha.
    """
    req_id = str(int(time.time() * 1000) % 10000)
    query = f'{req_id}|{domain}'

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(TIMEOUT)

    addr = (server, port)
    errors = 0
    start = time.time()

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            sock.sendto(query.encode(), addr)
            data, _ = sock.recvfrom(1024)
            response = data.decode(errors='ignore').strip()

            elapsed_ms = (time.time() - start) * 1000

            if '|' not in response:
                errors += 1
                continue

            resp_id, resp_domain, ip = response.split('|', 2)
            if resp_id != req_id:
                errors += 1
                continue

            sock.close()

            if ip == 'NOT_FOUND':
                return None, elapsed_ms, errors

            return ip, elapsed_ms, errors

        except socket.timeout:
            errors += 1
            print(f'  DNS timeout (tentativa {attempt}/{MAX_RETRIES})')
            continue
        except OSError as e:
            errors += 1
            print(f'  Erro DNS: {e}')
            continue

    sock.close()
    elapsed_ms = (time.time() - start) * 1000
    return None, elapsed_ms, errors


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('Uso: python dns/dns_client.py <servidor_dns> <dominio> [porta]')
        sys.exit(1)

    server = sys.argv[1]
    domain = sys.argv[2]
    port = int(sys.argv[3]) if len(sys.argv) > 3 else DNS_PORT

    ip, elapsed_ms, errors = resolve(server, domain, port)
    if ip:
        print(f'{domain} -> {ip}  ({elapsed_ms:.2f} ms, {errors} erros)')
    else:
        print(f'Falha ao resolver {domain} ({elapsed_ms:.2f} ms, {errors} erros)')
        sys.exit(1)
