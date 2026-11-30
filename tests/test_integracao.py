"""Testes de integração.

Sobem um servidor HTTP local que imita a AwesomeAPI. Assim o teste exercita
o fluxo real (HTTP de verdade -> transformação -> SQLite de verdade), sem
depender da internet nem do estado da API externa.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.api_client import CotacaoApiClient
from app.exceptions import ErroComunicacaoAPI, RespostaInvalidaAPI
from app.repository import CotacaoRepository
from app.service import SincronizacaoService

RESPOSTA_OK = {
    "USDBRL": {
        "code": "USD", "codein": "BRL", "name": "Dólar Americano/Real Brasileiro",
        "high": "5.40", "low": "5.30", "pctChange": "0.5",
        "bid": "5.35", "ask": "5.36", "timestamp": "1761900000",
    },
    "EURBRL": {
        "code": "EUR", "codein": "BRL", "name": "Euro/Real Brasileiro",
        "high": "6.20", "low": "6.10", "pctChange": "-0.2",
        "bid": "6.15", "ask": "6.17", "timestamp": "1761900000",
    },
}


class FakeApi:
    """Servidor local cujo comportamento é definido por teste."""

    def __init__(self, status=200, corpo=None, bruto=None):
        self.status, self.corpo, self.bruto, self.chamadas = status, corpo, bruto, 0
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                fake.chamadas += 1
                self.send_response(fake.status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                payload = fake.bruto if fake.bruto is not None else json.dumps(fake.corpo)
                self.wfile.write(payload.encode())

            def log_message(self, *a):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def parar(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def repo(tmp_path):
    return CotacaoRepository(str(tmp_path / "teste.db"))


@pytest.fixture
def api():
    criadas = []

    def criar(**kw):
        f = FakeApi(**kw)
        criadas.append(f)
        return f

    yield criar
    for f in criadas:
        f.parar()


def servico(fake, repo, tentativas=3):
    client = CotacaoApiClient(base_url=fake.url, timeout=2, tentativas=tentativas, espera=0)
    return SincronizacaoService(client, repo)


def test_fluxo_completo_grava_dados_transformados(api, repo):
    fake = api(corpo=RESPOSTA_OK)
    resultado = servico(fake, repo).sincronizar(["USD-BRL", "EUR-BRL"])

    assert resultado == {"recebidos": 2, "inseridos": 2}
    usd = repo.listar("USD-BRL")[0]
    assert usd["compra"] == 5.35
    assert usd["spread"] == pytest.approx(0.01)
    assert usd["cotado_em"].startswith("2025-")  # timestamp convertido para ISO


def test_nao_duplica_ao_sincronizar_duas_vezes(api, repo):
    fake = api(corpo=RESPOSTA_OK)
    svc = servico(fake, repo)
    svc.sincronizar(["USD-BRL", "EUR-BRL"])
    segunda = svc.sincronizar(["USD-BRL", "EUR-BRL"])

    assert segunda["inseridos"] == 0
    assert len(repo.listar()) == 2


def test_erro_500_faz_retentativas_e_nao_grava(api, repo):
    fake = api(status=503, corpo={})
    with pytest.raises(ErroComunicacaoAPI):
        servico(fake, repo, tentativas=3).sincronizar(["USD-BRL"])
    assert fake.chamadas == 3
    assert repo.listar() == []


def test_json_invalido_e_rejeitado(api, repo):
    fake = api(bruto="isto não é json")
    with pytest.raises(RespostaInvalidaAPI):
        servico(fake, repo).sincronizar(["USD-BRL"])
    assert repo.listar() == []


def test_campos_faltando_e_rejeitado(api, repo):
    fake = api(corpo={"USDBRL": {"code": "USD", "codein": "BRL"}})
    with pytest.raises(RespostaInvalidaAPI):
        servico(fake, repo).sincronizar(["USD-BRL"])
    assert repo.listar() == []


def test_valor_nao_numerico_e_rejeitado(api, repo):
    ruim = {"USDBRL": {**RESPOSTA_OK["USDBRL"], "bid": "abc"}}
    fake = api(corpo=ruim)
    with pytest.raises(RespostaInvalidaAPI):
        servico(fake, repo).sincronizar(["USD-BRL"])


def test_api_fora_do_ar(repo):
    client = CotacaoApiClient(base_url="http://127.0.0.1:1", timeout=1, tentativas=2, espera=0)
    with pytest.raises(ErroComunicacaoAPI):
        SincronizacaoService(client, repo).sincronizar(["USD-BRL"])
