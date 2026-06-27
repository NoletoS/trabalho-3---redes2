# Segundo Trabalho - 3ª Avaliação de Redes de Computadores II

## Dados gerais

- **Disciplina:** Redes de Computadores II
- **Curso:** Bacharelado em Sistemas de Informação - UFPI/CSHNB
- **Avaliação:** Terceira Avaliação de Redes de Computadores II - 2026.1
- **Valor:** 10,0 pontos
- **Entrega:** 26/06/2026
- **Tipo:** Trabalho individual

---

## Tema

**Evolução de Arquitetura: Servidor HTTP Simplificado sobre R-UDP/TCP e Resolução de Nomes Local (DNS).**

O trabalho consiste em evoluir o projeto anterior de transferência de arquivos TCP vs R-UDP para um sistema com:

- Mini servidor HTTP/1.1 simplificado;
- funcionamento sobre TCP nativo e R-UDP;
- resolução de nomes local usando Mini-DNS via UDP;
- testes com Docker, `tc qdisc`, Wireshark/TCPDump e gráficos.

---

## Objetivo principal

Transformar o par Cliente/Servidor do trabalho anterior em um **miniservidor web funcional**, capaz de servir páginas HTML e arquivos estáticos simples usando:

- **HTTP sobre TCP nativo**;
- **HTTP sobre R-UDP**;
- **DNS local via UDP antes da requisição HTTP**.

O cliente não deve acessar o servidor diretamente pelo IP. Ele deve primeiro consultar o DNS local para descobrir o IP do servidor web.

---

## Fluxo obrigatório da arquitetura

```text
Cliente Web
   |
   | 1. Consulta DNS via UDP
   v
Servidor DNS Local
   |
   | 2. Responde o IP do Servidor Web
   v
Cliente Web
   |
   | 3. Faz requisição HTTP GET via TCP ou R-UDP
   v
Servidor Web
   |
   | 4. Responde com página HTML ou arquivo estático
   v
Cliente Web
```

Ordem esperada:

```text
DNS Query -> DNS Response -> HTTP GET -> HTTP Response
```

---

## O que precisa implementar

### 1. Mini-DNS local

O DNS deve ser implementado em Python usando **UDP nativo**.

Requisitos:

- Servidor DNS operando via UDP;
- porta 53 ou porta customizada, como 5353;
- resolução de nomes tipo A IPv4;
- uso de tabela local, arquivo `.txt` ou estrutura em memória;
- arquivo sugerido: `hosts.txt`;
- formato simplificado com os campos:
  - `ID`;
  - `Name`;
  - `IP`.

Exemplo de consulta:

```text
1234|web.local
```

Exemplo de resposta:

```text
1234|web.local|172.20.0.3
```

O cliente DNS deve ter timeout, pois UDP não retransmite automaticamente pacotes perdidos.

---

### 2. Mini servidor HTTP/1.1

O servidor web deve processar requisições **GET** legítimas e servir arquivos da pasta web.

Requisitos obrigatórios:

- aceitar requisições `GET`;
- servir páginas HTML e arquivos estáticos;
- responder `HTTP/1.1 200 OK` quando o arquivo existir;
- responder `HTTP/1.1 404 Not Found` quando o arquivo não existir;
- enviar cabeçalhos básicos:
  - `HTTP/1.1 200 OK` ou `HTTP/1.1 404 Not Found`;
  - `Content-Type`;
  - `Content-Length`;
  - `X-Custom-Auth`.

Exemplo de resposta HTTP:

```http
HTTP/1.1 200 OK
Content-Type: text/html
Content-Length: 1024
X-Custom-Auth: MATRICULA-NOME
Connection: close

<html>...</html>
```

---

### 3. Transporte HTTP em dois modos

O sistema deve permitir alternar dinamicamente entre:

- HTTP sobre **TCP nativo**;
- HTTP sobre **R-UDP**.

Exemplo de execução esperada:

```bash
python3 web/web_client.py tcp web.local /index.html A 1
python3 web/web_client.py rudp web.local /index.html A 1
```

---

### 4. Reuso do projeto anterior

O trabalho deve reaproveitar:

- containers Docker;
- scripts de controle de tráfego com `tc qdisc`;
- camada R-UDP;
- controle de fluxo;
- controle de erros;
- validação com Wireshark/TCPDump;
- scripts de gráficos;
- estrutura de logs.

---

## Cenários obrigatórios de teste

Usar os mesmos cenários do trabalho anterior:

| Cenário | Perda de pacotes | Delay |
|---|---:|---:|
| A | 0% | 10 ms |
| B | 5% | 50 ms |
| C | 10% | 100 ms |

---

## Arquivos de teste obrigatórios

Usar arquivos de tamanhos diferentes:

| Arquivo | Tamanho aproximado |
|---|---:|
| Pequeno | 100 KB |
| Médio | 1 MB |
| Grande | 10 MB |

Cada cenário deve ser executado pelo menos **10 vezes** para gerar:

- média;
- desvio-padrão;
- mínimo;
- máximo;
- taxa de transferência;
- taxa de erro, quando aplicável.

---

## Métricas importantes

O sistema deve medir e registrar:

- tempo de resolução DNS;
- tempo de carregamento HTTP;
- tempo total;
- throughput;
- protocolo usado: TCP ou R-UDP;
- cenário: A, B ou C;
- tamanho do arquivo;
- status HTTP: 200 ou 404;
- retransmissões, no caso do R-UDP;
- erros ou falhas de resolução.

Sugestão de CSV:

```csv
protocolo,cenario,arquivo,tamanho_bytes,execucao,tempo_dns_ms,tempo_http_ms,tempo_total_ms,throughput_bps,status_http,retransmissoes,erros
```

---

## Capturas Wireshark/TCPDump

As capturas `.pcap` devem provar o fluxo completo:

```text
DNS -> HTTP
```

Para TCP, o Wireshark deve mostrar:

```text
DNS Query
DNS Response
TCP SYN
TCP SYN/ACK
TCP ACK
HTTP GET
HTTP/1.1 200 OK
```

Para R-UDP, o Wireshark deve mostrar:

```text
DNS Query
DNS Response
Pacotes UDP da camada R-UDP
ACKs da camada R-UDP
Resposta HTTP transportada pelo R-UDP
```

Filtros úteis:

```text
udp.port == 5353
```

```text
tcp.port == 8080
```

```text
udp.port == 5002
```

Filtro combinado TCP:

```text
udp.port == 5353 or tcp.port == 8080
```

Filtro combinado R-UDP:

```text
udp.port == 5353 or udp.port == 5002
```

---

## Gráficos esperados

O PDF pede gráficos de:

- taxa de transferência com DNS nos 3 cenários;
- comparação entre TCP e R-UDP;
- testes com arquivos de 100 KB, 1 MB e 10 MB;
- estatísticas com média, desvio-padrão, mínimo e máximo;
- taxa de erro, quando aplicável.

Gráficos recomendados:

- throughput TCP vs R-UDP por cenário;
- tempo total TCP vs R-UDP por cenário;
- tempo de DNS por cenário;
- throughput por tamanho de arquivo;
- retransmissões no R-UDP.

---

## Critérios de avaliação

| Critério | O que será avaliado | Pontos |
|---|---|---:|
| Integração e Reuso | Reuso da camada R-UDP e ambiente Docker multi-container com nó DNS | 1,5 |
| Módulo DNS Local | DNS simplificado sobre UDP e resolução por arquivo local | 2,5 |
| Miniservidor HTTP/1.1 | GET, 404, cabeçalhos básicos e `X-Custom-Auth` | 2,5 |
| Validação Wireshark e Gráficos | `.pcap` com fluxo DNS -> HTTP e gráficos TCP vs R-UDP | 1,5 |
| Relatório SBC e Respostas | Discussão técnica e perguntas obrigatórias | 1,0 |
| Vídeo Demonstrativo | Vídeo de até 15 minutos mostrando funcionamento com perda ativa | 1,0 |

Total: **10,0 pontos**.

---

## Entrega esperada

A entrega deve conter:

1. **Código no GitHub**
   - Cliente;
   - Servidor Web;
   - Servidor DNS;
   - Dockerfile;
   - Docker Compose;
   - script de geração de gráficos em Python.

2. **Arquivos de captura**
   - `.pcap` com o fluxo completo;
   - comprovação da sequência DNS -> HTTP.

3. **Relatório em PDF**
   - modelo SBC;
   - análises comparativas;
   - dados estatísticos;
   - respostas obrigatórias.

4. **Vídeo no YouTube**
   - demonstração prática do sistema;
   - máximo de 15 minutos.

---

## Perguntas obrigatórias do relatório

### 1. DNS com perda de pacotes

Responder:

- Como a perda de pacotes afetou o tempo de resolução DNS?
- Como isso se compara ao download HTTP via TCP/R-UDP?
- O cliente DNS precisou implementar timeout?

Ideia principal:

O DNS usa UDP nativo, então não possui retransmissão automática. Com perda de pacotes, o cliente DNS precisa usar timeout e tentar novamente. Já TCP tem retransmissão própria, e R-UDP usa a confiabilidade implementada pelo aluno.

---

### 2. Overhead dos cabeçalhos HTTP

Responder:

- Qual foi o impacto visual nos gráficos?
- Qual foi o impacto métrico dos cabeçalhos HTTP?
- Como isso se compara ao protocolo textual customizado do trabalho anterior?

Ideia principal:

Os cabeçalhos HTTP aumentam os bytes transmitidos. Esse impacto é maior em arquivos pequenos, como 100 KB, e menor em arquivos grandes, como 1 MB e 10 MB.

---

### 3. Ordem dos pacotes no Wireshark

Responder:

- O fluxo seguiu a arquitetura esperada?
- Mostrar prints comprovando a transição entre DNS e HTTP.

Para TCP, mostrar:

```text
DNS Query -> DNS Response -> TCP Handshake -> HTTP GET -> HTTP Response
```

Para R-UDP, mostrar:

```text
DNS Query -> DNS Response -> Primeira transmissão R-UDP -> ACKs -> Resposta HTTP
```

---

## Penalidades e pontos de atenção

O PDF da 3ª avaliação não apresenta uma seção separada chamada “Penalidades”, mas a perda de pontos fica clara pelos critérios de avaliação.

Atenção especial para não perder ponto:

- Sem DNS local funcional, perde grande parte dos 2,5 pontos do módulo DNS.
- Sem HTTP/1.1 simplificado funcional, perde grande parte dos 2,5 pontos do miniservidor HTTP.
- Sem R-UDP reaproveitado, prejudica integração e comparação TCP vs R-UDP.
- Sem Docker multi-container com DNS, prejudica a integração e reuso.
- Sem `.pcap`, prints ou validação Wireshark/TCPDump, prejudica 1,5 ponto.
- Sem gráficos comparativos, prejudica validação e análise estatística.
- Sem relatório SBC e respostas obrigatórias, perde até 1,0 ponto.
- Sem vídeo demonstrativo, perde até 1,0 ponto.
- Sem 10 execuções por cenário/tamanho/protocolo, os dados estatísticos ficam fracos.
- Usar IP direto no cliente, sem consultar DNS antes, fere a arquitetura pedida.
- Não mostrar a ordem DNS -> HTTP no Wireshark compromete a validação.

Cuidados herdados do trabalho anterior:

- Evitar trabalhos idênticos.
- Não usar bibliotecas de alto nível como Scapy ou frameworks prontos de rede.
- Manter o `X-Custom-Auth` para identificar o tráfego.
- Não inventar resultados, gráficos ou capturas.

---

## Checklist final

Antes de entregar, confirmar:

- [ ] DNS UDP funcionando.
- [ ] Cliente consulta DNS antes do HTTP.
- [ ] Servidor HTTP TCP funcionando.
- [ ] Servidor HTTP R-UDP funcionando.
- [ ] Resposta `200 OK` funcionando.
- [ ] Resposta `404 Not Found` funcionando.
- [ ] Cabeçalhos `Content-Type`, `Content-Length` e `X-Custom-Auth` presentes.
- [ ] Cenário A testado.
- [ ] Cenário B testado.
- [ ] Cenário C testado.
- [ ] Arquivo 100 KB testado.
- [ ] Arquivo 1 MB testado.
- [ ] Arquivo 10 MB testado.
- [ ] Cada combinação executada pelo menos 10 vezes.
- [ ] Logs CSV gerados.
- [ ] Gráficos gerados.
- [ ] `.pcap` gerado.
- [ ] Wireshark mostra DNS -> HTTP.
- [ ] Relatório SBC atualizado.
- [ ] Perguntas obrigatórias respondidas.
- [ ] Vídeo demonstrativo gravado.
- [ ] Código enviado ao GitHub.
