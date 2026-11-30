"""Camada de comunicação com a API externa (AwesomeAPI).

Todo o conhecimento sobre HTTP, URL, timeout e retry fica isolado aqui.
O restante da aplicação só enxerga dicionários já validados.
"""
import logging
import time

import requests

from app.exceptions import ErroComunicacaoAPI, RespostaInvalidaAPI

logger = logging.getLogger(__name__)

URL_PADRAO = "https://economia.awesomeapi.com.br"
CAMPOS_OBRIGATORIOS = ("code", "codein", "name", "bid", "ask", "high", "low", "timestamp")


class CotacaoApiClient:
    def __init__(self, base_url=URL_PADRAO, timeout=5, tentativas=3, espera=1.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.tentativas = tentativas
        self.espera = espera

    def buscar_cotacoes(self, pares):
        """Busca as cotações de uma lista de pares, ex.: ['USD-BRL', 'EUR-BRL'].

        Retorna uma lista de dicionários validados.
        Levanta ErroComunicacaoAPI ou RespostaInvalidaAPI em caso de falha.
        """
        if not pares:
            raise ValueError("Informe ao menos um par de moedas.")
        url = f"{self.base_url}/json/last/{','.join(pares)}"
        dados = self._get_json(url)
        return self._validar(dados)

    def _get_json(self, url):
        ultimo_erro = None
        for tentativa in range(1, self.tentativas + 1):
            try:
                resposta = requests.get(url, timeout=self.timeout)
                if resposta.status_code >= 500:
                    raise ErroComunicacaoAPI(f"API indisponível (HTTP {resposta.status_code})")
                if resposta.status_code != 200:
                    # 4xx não adianta tentar de novo
                    raise RespostaInvalidaAPI(f"Requisição rejeitada (HTTP {resposta.status_code})")
                try:
                    return resposta.json()
                except ValueError as exc:
                    raise RespostaInvalidaAPI("A resposta não é um JSON válido") from exc
            except RespostaInvalidaAPI:
                raise
            except (requests.Timeout, requests.ConnectionError) as exc:
                ultimo_erro = ErroComunicacaoAPI(f"Falha de comunicação: {exc}")
            except ErroComunicacaoAPI as exc:
                ultimo_erro = exc
            logger.warning("Tentativa %d/%d falhou: %s", tentativa, self.tentativas, ultimo_erro)
            if tentativa < self.tentativas:
                time.sleep(self.espera * tentativa)  # espera crescente
        raise ultimo_erro

    @staticmethod
    def _validar(dados):
        if not isinstance(dados, dict) or not dados:
            raise RespostaInvalidaAPI("Formato inesperado: esperado objeto JSON não vazio")
        itens = []
        for chave, item in dados.items():
            if not isinstance(item, dict):
                raise RespostaInvalidaAPI(f"Item '{chave}' não é um objeto")
            faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in item]
            if faltando:
                raise RespostaInvalidaAPI(f"Item '{chave}' sem campos: {', '.join(faltando)}")
            itens.append(item)
        return itens
