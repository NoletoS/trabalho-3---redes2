"""
Servidor DNS simplificado.
Escuta na porta 5353/UDP, lê hosts.txt e responde consultas do tipo A (IPv4).

Formato da consulta:
    ID|NOME_DOMINIO

Formato da resposta:
    ID|NOME_DOMINIO|IP
    ID|NOME_DOMINIO|NOT_FOUND  (se não encontrado)
"""

import socket
import os
import sys

HOST = '0.0.0.0'
PORT = 5353

def load_hosts(filepath=None):
    """Carrega o mapeamento domínio -> IP do arquivo hosts.txt."""
    if filepath is None:
        filepath = os.path.join(os.path.dirname(__file__), 'hosts.txt')
    mapping = {}
    try:
        with open(filepath, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                parts = line.split()
                if len(parts) >= 2:
                    mapping[parts[0].lower()] = parts[1]
    except FileNotFoundError:
        print(f'Aviso: arquivo {filepath} não encontrado.')
    return mapping


def start_dns_server(host=HOST, port=PORT):
    """Inicia o servidor DNS."""
    mapping = load_hosts()
    print(f'DNS Server: {len(mapping)} entradas carregadas')
    for domain, ip in mapping.items():
        print(f'  {domain} -> {ip}')

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))
    sock.settimeout(1.0)

    print(f'Servidor DNS ouvindo em {host}:{port} (UDP)')
    print('Pressione Ctrl+C para parar.\n')

    try:
        while True:
            try:
                data, addr = sock.recvfrom(1024)
            except socket.timeout:
                continue

            query = data.decode(errors='ignore').strip()
            print(f'Consulta recebida de {addr}: {query}')

            if '|' not in query:
                print(f'  Formato inválido: ignorando')
                continue

            req_id, domain = query.split('|', 1)
            domain = domain.strip().lower()

            ip = mapping.get(domain)
            if ip:
                response = f'{req_id}|{domain}|{ip}'
                print(f'  Resposta: {domain} -> {ip}')
            else:
                response = f'{req_id}|{domain}|NOT_FOUND'
                print(f'  Resposta: {domain} -> NOT_FOUND')

            sock.sendto(response.encode(), addr)
    except KeyboardInterrupt:
        print('\nDNS Server encerrado.')
    finally:
        sock.close()


if __name__ == '__main__':
    start_dns_server()
