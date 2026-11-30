"""Exceções específicas da integração."""


class IntegracaoError(Exception):
    """Erro base da integração."""


class ErroComunicacaoAPI(IntegracaoError):
    """Falha de rede, timeout ou status HTTP inesperado após as tentativas."""


class RespostaInvalidaAPI(IntegracaoError):
    """A API respondeu, mas o conteúdo não é JSON ou não tem o formato esperado."""
