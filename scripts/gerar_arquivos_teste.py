"""
Script para gerar arquivos de teste de tamanhos específicos.

Uso:
    python scripts/gerar_arquivos_teste.py
"""

import os

WWW_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'web', 'www')


def gerar_arquivo_html(nome, tamanho_bytes):
    """Gera um arquivo HTML com padding para atingir o tamanho desejado."""
    cabecalho = (
        f'<!DOCTYPE html>\n'
        f'<html><head><title>{nome}</title></head><body>\n'
        f'<h1>{nome}</h1>\n'
        f'<p>Arquivo de teste gerado automaticamente.</p>\n'
        f'<!-- {tamanho_bytes} bytes -->\n'
    ).encode()

    padding_size = max(0, tamanho_bytes - len(cabecalho) - 20)
    padding = f'<!-- {"x" * padding_size} -->\n'.encode() if padding_size > 0 else b''
    rodape = b'</body></html>\n'

    conteudo = cabecalho + padding + rodape
    # Ajusta padding para tamanho exato
    if len(conteudo) < tamanho_bytes:
        diff = tamanho_bytes - len(conteudo)
        padding = b'<!-- ' + b'x' * diff + b' -->\n'
        # Remove padding antigo e coloca novo ajustado
        cabecalho2 = (
            f'<!DOCTYPE html>\n'
            f'<html><head><title>{nome}</title></head><body>\n'
            f'<h1>{nome}</h1>\n'
            f'<p>Arquivo de teste gerado automaticamente.</p>\n'
        ).encode()
        padding2 = b'<!-- ' + b'x' * (tamanho_bytes - len(cabecalho2) - len(rodape)) + b' -->\n'
        conteudo = cabecalho2 + padding2 + rodape
    elif len(conteudo) > tamanho_bytes:
        conteudo = conteudo[:tamanho_bytes]

    caminho = os.path.join(WWW_DIR, nome)
    with open(caminho, 'wb') as f:
        f.write(conteudo)

    tamanho_real = len(conteudo)
    print(f'  {nome}: {tamanho_real} bytes (solicitado: {tamanho_bytes})')
    return tamanho_real


def main():
    os.makedirs(WWW_DIR, exist_ok=True)
    print('Gerando arquivos de teste em:', WWW_DIR)

    arquivos = [
        ('arquivo_100kb.html', 100 * 1024),    # 102400 bytes
        ('arquivo_1mb.html', 1 * 1024 * 1024),  # 1048576 bytes
        ('arquivo_10mb.html', 10 * 1024 * 1024), # 10485760 bytes
    ]

    for nome, tamanho in arquivos:
        gerar_arquivo_html(nome, tamanho)

    print('\nArquivos gerados com sucesso!')


if __name__ == '__main__':
    main()
