"""Orquestra a integração: API -> transformação -> persistência."""
import logging

from app.transformer import transformar_lista

logger = logging.getLogger(__name__)


class SincronizacaoService:
    def __init__(self, client, repository):
        self.client = client
        self.repository = repository

    def sincronizar(self, pares):
        itens = self.client.buscar_cotacoes(pares)
        registros = transformar_lista(itens)
        inseridos = self.repository.salvar(registros)
        logger.info("%d recebidos, %d novos gravados", len(registros), inseridos)
        return {"recebidos": len(registros), "inseridos": inseridos}
