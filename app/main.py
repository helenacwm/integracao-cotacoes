"""Ponto de entrada (linha de comando).

Uso:
    python -m app.main sync [PAR ...]   # busca na API e grava no banco
    python -m app.main listar [PAR]     # mostra o que foi gravado
"""
import logging
import sys

from app.api_client import CotacaoApiClient
from app.exceptions import IntegracaoError
from app.repository import CotacaoRepository
from app.service import SincronizacaoService

PARES_PADRAO = ["USD-BRL", "EUR-BRL", "BTC-BRL"]


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    argv = sys.argv[1:] if argv is None else argv
    comando = argv[0] if argv else "sync"
    repo = CotacaoRepository()

    if comando == "sync":
        pares = argv[1:] or PARES_PADRAO
        try:
            resultado = SincronizacaoService(CotacaoApiClient(), repo).sincronizar(pares)
        except IntegracaoError as exc:
            print(f"Erro na integração: {exc}")
            return 1
        print(f"Recebidos: {resultado['recebidos']} | Novos gravados: {resultado['inseridos']}")
        return 0

    if comando == "listar":
        for r in repo.listar(argv[1] if len(argv) > 1 else None):
            print(f"{r['cotado_em']}  {r['par']:8}  compra={r['compra']:<12} venda={r['venda']:<12} spread={r['spread']}")
        return 0

    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
