"""
Script de análise estatística dos resultados HTTP (DNS + GET).
Lê logs/resultados_http2.csv e gera gráficos em graphs2/.

Uso: python analysis/gerar_graficos_http2.py
"""

import os
import sys
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
LOGS_DIR = os.path.join(BASE_DIR, 'logs')
GRAPHS_DIR = os.path.join(BASE_DIR, 'graphs2')
CSV_FILE = os.path.join(LOGS_DIR, 'resultados_http2.csv')


def load_data():
    if not os.path.isfile(CSV_FILE):
        print(f'Erro: arquivo {CSV_FILE} não encontrado.')
        sys.exit(1)

    df = pd.read_csv(CSV_FILE)
    # Garantir tipos numéricos
    for col in ['tempo_dns_ms', 'tempo_http_ms', 'tempo_total_ms',
                'throughput_bps', 'retransmissoes', 'erros', 'tamanho_bytes', 'execucao']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Throughput original do CSV considera apenas a fase HTTP.
    # Para analisar DNS + HTTP juntos, derivamos a taxa com base no tempo total.
    df['taxa_com_dns_bps'] = np.where(
        df['tempo_total_ms'] > 0,
        (df['tamanho_bytes'] * 8) / (df['tempo_total_ms'] / 1000.0),
        0,
    )
    df['taxa_erro_pct'] = np.where(
        (df['erros'] > 0) | (df['status_http'] != 200),
        100.0,
        0.0,
    )

    print(f'Dados carregados: {len(df)} execuções\n')
    return df


def print_stats(df):
    print('=' * 70)
    print('ESTATÍSTICAS HTTP POR PROTOCOLO E CENÁRIO')
    print('=' * 70)

    for protocolo in sorted(df['protocolo'].unique()):
        for cenario in sorted(df['cenario'].unique()):
            subset = df[(df['protocolo'] == protocolo) & (df['cenario'] == cenario)]
            if subset.empty:
                continue
            for arquivo in sorted(subset['arquivo'].unique()):
                sub = subset[subset['arquivo'] == arquivo]
                print(f'\n{protocolo} | {cenario} | {arquivo} ({len(sub)} execuções)')
                print('-' * 50)
                print(f'  Tempo DNS (ms):   média={sub["tempo_dns_ms"].mean():.2f} '
                      f'desv={sub["tempo_dns_ms"].std():.2f} '
                      f'min={sub["tempo_dns_ms"].min():.2f} '
                      f'max={sub["tempo_dns_ms"].max():.2f}')
                print(f'  Tempo HTTP (ms):  média={sub["tempo_http_ms"].mean():.2f} '
                      f'desv={sub["tempo_http_ms"].std():.2f} '
                      f'min={sub["tempo_http_ms"].min():.2f} '
                      f'max={sub["tempo_http_ms"].max():.2f}')
                print(f'  Tempo Total (ms): média={sub["tempo_total_ms"].mean():.2f} '
                      f'desv={sub["tempo_total_ms"].std():.2f}')
                print(f'  Throughput (bps): média={sub["throughput_bps"].mean():.2f} '
                      f'desv={sub["throughput_bps"].std():.2f}')
                if 'retransmissoes' in sub.columns:
                    print(f'  Retransmissões:   média={sub["retransmissoes"].mean():.2f}')


def plot_throughput_comparison(df):
    stats = df.groupby(['protocolo', 'cenario', 'arquivo'])['throughput_bps'].agg(['mean', 'std']).reset_index()

    for arquivo in sorted(df['arquivo'].unique()):
        sub = stats[stats['arquivo'] == arquivo]
        cenarios = sorted(sub['cenario'].unique())

        def get(proto, c, col):
            r = sub[(sub['protocolo'] == proto) & (sub['cenario'] == c)]
            return r[col].values[0] if not r.empty else 0

        tcp_means = [get('TCP', c, 'mean') for c in cenarios]
        tcp_stds  = [get('TCP', c, 'std')  for c in cenarios]
        rudp_means = [get('RUDP', c, 'mean') for c in cenarios]
        rudp_stds  = [get('RUDP', c, 'std')  for c in cenarios]

        x = np.arange(len(cenarios))
        width = 0.35
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.bar(x - width/2, tcp_means, width, yerr=tcp_stds, label='TCP', capsize=5)
        ax.bar(x + width/2, rudp_means, width, yerr=rudp_stds, label='RUDP', capsize=5)
        ax.set_xlabel('Cenário')
        ax.set_ylabel('Throughput (bps)')
        ax.set_title(f'Throughput HTTP: TCP vs R-UDP ({arquivo})')
        ax.set_xticks(x)
        ax.set_xticklabels([f'Cenário {c}' for c in cenarios])
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        plt.tight_layout()

        fname = f'throughput_http_{arquivo.replace(".html", "")}.png'
        path = os.path.join(GRAPHS_DIR, fname)
        plt.savefig(path, dpi=150)
        plt.close()
        print(f'Gráfico salvo: {path}')


def plot_transfer_rate_with_dns(df):
    stats = df.groupby(['protocolo', 'cenario', 'arquivo'])['taxa_com_dns_bps'].agg(['mean', 'std']).reset_index()

    for arquivo in sorted(df['arquivo'].unique()):
        sub = stats[stats['arquivo'] == arquivo]
        cenarios = sorted(sub['cenario'].unique())

        def get(proto, c, col):
            r = sub[(sub['protocolo'] == proto) & (sub['cenario'] == c)]
            return r[col].values[0] if not r.empty else 0

        tcp_means = [get('TCP', c, 'mean') for c in cenarios]
        tcp_stds = [get('TCP', c, 'std') for c in cenarios]
        rudp_means = [get('RUDP', c, 'mean') for c in cenarios]
        rudp_stds = [get('RUDP', c, 'std') for c in cenarios]

        x = np.arange(len(cenarios))
        width = 0.35
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.bar(x - width/2, tcp_means, width, yerr=tcp_stds, label='TCP', capsize=5)
        ax.bar(x + width/2, rudp_means, width, yerr=rudp_stds, label='RUDP', capsize=5)
        ax.set_xlabel('Cenário')
        ax.set_ylabel('Taxa de transferência com DNS (bps)')
        ax.set_title(f'Taxa de transferência com DNS: TCP vs R-UDP ({arquivo})')
        ax.set_xticks(x)
        ax.set_xticklabels([f'Cenário {c}' for c in cenarios])
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        plt.tight_layout()

        fname = f'taxa_transferencia_com_dns_{arquivo.replace(".html", "")}.png'
        path = os.path.join(GRAPHS_DIR, fname)
        plt.savefig(path, dpi=150)
        plt.close()
        print(f'Gráfico salvo: {path}')


def plot_total_time_comparison(df):
    stats = df.groupby(['protocolo', 'cenario', 'arquivo'])['tempo_total_ms'].agg(['mean', 'std']).reset_index()

    for arquivo in sorted(df['arquivo'].unique()):
        sub = stats[stats['arquivo'] == arquivo]
        cenarios = sorted(sub['cenario'].unique())

        def get(proto, c, col):
            r = sub[(sub['protocolo'] == proto) & (sub['cenario'] == c)]
            return r[col].values[0] if not r.empty else 0

        x = np.arange(len(cenarios))
        width = 0.35
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.bar(x - width/2, [get('TCP', c, 'mean') for c in cenarios], width,
               yerr=[get('TCP', c, 'std') for c in cenarios], label='TCP', capsize=5, color='steelblue')
        ax.bar(x + width/2, [get('RUDP', c, 'mean') for c in cenarios], width,
               yerr=[get('RUDP', c, 'std') for c in cenarios], label='RUDP', capsize=5, color='coral')
        ax.set_xlabel('Cenário')
        ax.set_ylabel('Tempo Total (ms)')
        ax.set_title(f'Tempo Total HTTP: TCP vs R-UDP ({arquivo})')
        ax.set_xticks(x)
        ax.set_xticklabels([f'Cenário {c}' for c in cenarios])
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        plt.tight_layout()

        fname = f'tempo_http_{arquivo.replace(".html", "")}.png'
        path = os.path.join(GRAPHS_DIR, fname)
        plt.savefig(path, dpi=150)
        plt.close()
        print(f'Gráfico salvo: {path}')


def plot_dns_time(df):
    stats = df.groupby('cenario')['tempo_dns_ms'].agg(['mean', 'std']).reset_index()
    cenarios = sorted(stats['cenario'].unique())
    means = [stats[stats['cenario'] == c]['mean'].values[0] for c in cenarios]
    stds  = [stats[stats['cenario'] == c]['std'].values[0]  for c in cenarios]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(cenarios, means, yerr=stds, capsize=5, color='mediumseagreen')
    ax.set_xlabel('Cenário')
    ax.set_ylabel('Tempo de Resolução DNS (ms)')
    ax.set_title('Tempo de Resolução DNS por Cenário')
    ax.grid(axis='y', alpha=0.3)
    plt.tight_layout()

    path = os.path.join(GRAPHS_DIR, 'tempo_dns_por_cenario.png')
    plt.savefig(path, dpi=150)
    plt.close()
    print(f'Gráfico salvo: {path}')


def plot_throughput_by_file_size(df):
    for cenario in sorted(df['cenario'].unique()):
        sub = df[df['cenario'] == cenario]
        stats = sub.groupby(['protocolo', 'arquivo'])['throughput_bps'].agg(['mean', 'std']).reset_index()
        arquivos = sorted(stats['arquivo'].unique())
        labels = [a.replace('.html', '').replace('arquivo_', '') for a in arquivos]

        def get(proto, a):
            r = stats[(stats['protocolo'] == proto) & (stats['arquivo'] == a)]
            return r['mean'].values[0] if not r.empty else 0

        x = np.arange(len(arquivos))
        width = 0.35
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.bar(x - width/2, [get('TCP', a) for a in arquivos], width, label='TCP')
        ax.bar(x + width/2, [get('RUDP', a) for a in arquivos], width, label='RUDP')
        ax.set_xlabel('Arquivo')
        ax.set_ylabel('Throughput (bps)')
        ax.set_title(f'Throughput por Tamanho de Arquivo - Cenário {cenario}')
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        plt.tight_layout()

        path = os.path.join(GRAPHS_DIR, f'throughput_por_tamanho_cenario_{cenario}.png')
        plt.savefig(path, dpi=150)
        plt.close()
        print(f'Gráfico salvo: {path}')


def plot_retransmissions(df):
    rudp = df[df['protocolo'] == 'RUDP'].copy()
    if rudp.empty or 'retransmissoes' not in rudp.columns:
        print('  Sem dados de retransmissão R-UDP para gráfico.')
        return

    stats = rudp.groupby(['cenario', 'arquivo'])['retransmissoes'].agg(['mean', 'std']).reset_index()
    cenarios = sorted(rudp['cenario'].unique())
    arquivos = sorted(rudp['arquivo'].unique())

    x = np.arange(len(cenarios))
    width = 0.25
    fig, ax = plt.subplots(figsize=(10, 6))
    for i, arquivo in enumerate(arquivos):
        means = [stats[(stats['cenario'] == c) & (stats['arquivo'] == arquivo)]['mean'].values[0]
                 if not stats[(stats['cenario'] == c) & (stats['arquivo'] == arquivo)].empty else 0
                 for c in cenarios]
        stds  = [stats[(stats['cenario'] == c) & (stats['arquivo'] == arquivo)]['std'].values[0]
                 if not stats[(stats['cenario'] == c) & (stats['arquivo'] == arquivo)].empty else 0
                 for c in cenarios]
        offset = (i - 1) * width
        ax.bar(x + offset, means, width, yerr=stds, label=arquivo, capsize=3)

    ax.set_xlabel('Cenário')
    ax.set_ylabel('Retransmissões (média)')
    ax.set_title('Retransmissões R-UDP por Cenário e Arquivo')
    ax.set_xticks(x)
    ax.set_xticklabels([f'Cenário {c}' for c in cenarios])
    ax.legend()
    ax.grid(axis='y', alpha=0.3)
    plt.tight_layout()

    path = os.path.join(GRAPHS_DIR, 'retransmissoes_rudp.png')
    plt.savefig(path, dpi=150)
    plt.close()
    print(f'Gráfico salvo: {path}')


def plot_per_scenario(df):
    for cenario in sorted(df['cenario'].unique()):
        sub = df[df['cenario'] == cenario]
        fig, ax = plt.subplots(figsize=(10, 6))
        for protocolo in sorted(sub['protocolo'].unique()):
            data = sub[sub['protocolo'] == protocolo].sort_values('execucao')
            for arquivo in sorted(data['arquivo'].unique()):
                d = data[data['arquivo'] == arquivo]
                ax.plot(d['execucao'], d['throughput_bps'],
                        marker='o', linewidth=2, label=f'{protocolo} - {arquivo}')
        ax.set_xlabel('Execução')
        ax.set_ylabel('Throughput (bps)')
        ax.set_title(f'Throughput por Execução - Cenário {cenario}')
        ax.legend()
        ax.grid(alpha=0.3)
        plt.tight_layout()

        path = os.path.join(GRAPHS_DIR, f'execucoes_http_cenario_{cenario}.png')
        plt.savefig(path, dpi=150)
        plt.close()
        print(f'Gráfico salvo: {path}')


if __name__ == '__main__':
    df = load_data()
    print_stats(df)

    if len(df) == 0:
        print('Nenhum dado encontrado.')
        sys.exit(1)

    os.makedirs(GRAPHS_DIR, exist_ok=True)

    plot_throughput_comparison(df)
    plot_transfer_rate_with_dns(df)
    plot_total_time_comparison(df)
    plot_dns_time(df)
    plot_throughput_by_file_size(df)
    plot_retransmissions(df)
    plot_per_scenario(df)

    print(f'\nAnálise concluída. Gráficos salvos em {GRAPHS_DIR}/')
