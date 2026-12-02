#!/usr/bin/env python3
"""Impressora térmica de mentira, para testar sem impressora de verdade.

Escuta na porta 9100 (a mesma das impressoras de rede ESC/POS), recebe os tickets que o Boteco manda,
tira os códigos de controle e mostra o texto na tela. Também guarda cada ticket em impressora_virtual/.

    python3 scripts/impressora_virtual.py              # porta 9100
    python3 scripts/impressora_virtual.py 9101         # outra porta (ex.: uma para o Bar, outra para a Chapa)

No Boteco, cadastre a impressora com o IP DESTE computador (ex.: 192.168.15.8) e a porta escolhida.
Sem dependências: só Python 3.
"""

import datetime
import os
import re
import socket
import sys
import threading

PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 9100
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "impressora_virtual")

# Comandos ESC/POS mais comuns (com os bytes de parâmetro), para limpar o texto
COMANDOS = re.compile(
    rb"\x1b[@]|\x1b[!EaMt\-d{GJ]\S?|\x1b[pB]..|\x1dV.\S?|\x1d[!BHhkLwf].|\x1b\x74.|\x1c[.&]|\x10\x14...|\x1b\(.{0,6}",
    re.S,
)


def limpar(dados):
    texto = COMANDOS.sub(b"", dados)
    texto = bytes(b for b in texto if b in (9, 10) or b >= 32)
    for codificacao in ("cp860", "cp850", "latin-1"):
        try:
            return texto.decode(codificacao)
        except UnicodeDecodeError:
            continue
    return texto.decode("utf-8", "replace")


def atender(conexao, origem):
    dados = b""
    conexao.settimeout(5)
    try:
        while True:
            bloco = conexao.recv(65536)
            if not bloco:
                break
            dados += bloco
    except socket.timeout:
        pass
    finally:
        conexao.close()
    if not dados:
        return  # teste de conexão ("a impressora está ligada?")
    agora = datetime.datetime.now()
    texto = limpar(dados)
    os.makedirs(PASTA, exist_ok=True)
    nome = os.path.join(PASTA, "%s_porta%s.txt" % (agora.strftime("%Y%m%d_%H%M%S_%f"), PORTA))
    with open(nome, "w", encoding="utf-8") as arquivo:
        arquivo.write(texto)
    largura = 48
    print("\n" + "=" * largura)
    print(" TICKET  %s  (de %s, porta %s)" % (agora.strftime("%H:%M:%S"), origem[0], PORTA))
    print("-" * largura)
    print(texto.rstrip())
    print("=" * largura, flush=True)


def main():
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    servidor.bind(("0.0.0.0", PORTA))
    servidor.listen(10)
    print("Impressora virtual ouvindo na porta %s. Ctrl+C para parar." % PORTA, flush=True)
    try:
        while True:
            conexao, origem = servidor.accept()
            threading.Thread(target=atender, args=(conexao, origem), daemon=True).start()
    except KeyboardInterrupt:
        print("\nParada.")


if __name__ == "__main__":
    main()
