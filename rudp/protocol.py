"""
Protocolo R-UDP (Reliable UDP) — Stop-and-Wait.

Define a estrutura dos pacotes e as funções de criação,
validação e parsing usadas pelo cliente e servidor R-UDP.
"""

import hashlib
import socket
import struct
import time

# ─── Constantes ───────────────────────────────────────────────
TYPE_DATA = 0
TYPE_ACK = 1

HEADER_FORMAT = '! B I I 32s 64s'  # type, seq, payload_size, checksum, auth
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)  # 105 bytes

MAX_PAYLOAD_SIZE = 1200
TIMEOUT = 2.0  # segundos
BUFFER_SIZE = 1024 * 1024  # 1MB de buffer UDP


MATRICULA = '20239026543'
NOME = 'ghabriel'

# SHA-256 hex da concatenação matrícula + nome
AUTH_STRING = MATRICULA + NOME
AUTH_HASH = hashlib.sha256(AUTH_STRING.encode()).hexdigest()  # 64 caracteres


# ─── Funções do pacote ────────────────────────────────────────

def make_packet(seq_num, payload=b''):
    """Cria um pacote DATA com cabeçalho completo."""
    payload_size = len(payload)
    checksum = hashlib.sha256(payload).digest() if payload else b'\x00' * 32

    header = struct.pack(
        HEADER_FORMAT,
        TYPE_DATA,
        seq_num,
        payload_size,
        checksum,
        AUTH_HASH.encode()
    )
    return header + payload


def make_ack(seq_num):
    """Cria um pacote ACK confirmando o seq_num recebido."""
    header = struct.pack(
        HEADER_FORMAT,
        TYPE_ACK,
        seq_num,
        0,
        b'\x00' * 32,
        AUTH_HASH.encode()
    )
    return header


def parse_packet(packet):
    """Analisa um pacote e retorna (type, seq_num, payload, checksum_recebido) ou None."""
    if len(packet) < HEADER_SIZE:
        return None

    pkt_type, seq_num, payload_size, checksum_recv, auth = \
        struct.unpack(HEADER_FORMAT, packet[:HEADER_SIZE])

    payload = packet[HEADER_SIZE:HEADER_SIZE + payload_size]

    # Valida o checksum (apenas para pacotes DATA)
    if pkt_type == TYPE_DATA:
        expected_checksum = hashlib.sha256(payload).digest()
        if checksum_recv != expected_checksum:
            return None  # pacote corrompido

    return pkt_type, seq_num, payload, checksum_recv


def validate_auth(packet):
    """Verifica se o campo X-Custom-Auth do pacote é válido."""
    if len(packet) < HEADER_SIZE:
        return False
    _, _, _, _, auth = struct.unpack(HEADER_FORMAT, packet[:HEADER_SIZE])
    return auth.decode() == AUTH_HASH


# ─── Funções auxiliares de socket ────────────────────────────

def config_socket(sock):
    """Configura socket UDP com buffers grandes e reuso de porta."""
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, BUFFER_SIZE)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, BUFFER_SIZE)
    except OSError:
        pass


def flush_buffer(sock):
    """Limpa o buffer de recebimento do socket."""
    sock.setblocking(0)
    try:
        while True:
            sock.recvfrom(65535)
    except (socket.error, BlockingIOError):
        pass
    finally:
        sock.setblocking(1)


# ─── Utilitários ──────────────────────────────────────────────

def recv_packet(sock):
    """
    Tenta receber um pacote UDP e validá-lo.
    Retorna (type, seq_num, payload, addr) ou None em timeout ou se inválido.
    """
    try:
        data, addr = sock.recvfrom(HEADER_SIZE + MAX_PAYLOAD_SIZE)
    except socket.timeout:
        return None
    except OSError as e:
        print(f'[recv_packet] Erro de socket: {e}')
        return None

    # Valida autenticação (X-Custom-Auth)
    if not validate_auth(data):
        return None

    parsed = parse_packet(data)
    if parsed is None:
        return None

    pkt_type, seq_num, payload, _ = parsed

    return pkt_type, seq_num, payload, addr


def send_with_retry(sock, packet, addr, expected_ack_seq, timeout=TIMEOUT):
    """
    Envia um pacote e aguarda ACK. Reenvia em caso de timeout.
    Retorna número de retransmissões ou -1 se falhou.
    """
    sock.settimeout(timeout)
    retransmissions = 0
    max_retries = 8  # aumentado para mais resiliência

    while retransmissions <= max_retries:
        sock.sendto(packet, addr)

        while True:
            try:
                data, _ = sock.recvfrom(HEADER_SIZE)
            except socket.timeout:
                break  # timeout, vai retransmitir

            result = parse_packet(data)
            if result is None:
                continue
            pkt_type, seq_num, _, _ = result
            if pkt_type == TYPE_ACK and seq_num == expected_ack_seq:
                return retransmissions  # ACK recebido

        retransmissions += 1

    return -1  # falha após todas as tentativas



