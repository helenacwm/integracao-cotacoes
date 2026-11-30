"""Transformação dos dados da API para o modelo interno da aplicação."""
from datetime import datetime, timezone

from app.exceptions import RespostaInvalidaAPI


def transformar(item):
    """Converte um item bruto da API em um registro pronto para persistir.

    - converte textos numéricos em float
    - converte o timestamp Unix em ISO 8601 (UTC)
    - calcula o spread (ask - bid) e a variação percentual do dia
    """
    try:
        bid = float(item["bid"])
        ask = float(item["ask"])
        high = float(item["high"])
        low = float(item["low"])
        momento = datetime.fromtimestamp(int(item["timestamp"]), tz=timezone.utc)
    except (ValueError, TypeError, OverflowError, OSError) as exc:
        raise RespostaInvalidaAPI(f"Valores inválidos no item {item.get('code')}: {exc}") from exc

    if bid <= 0 or ask <= 0:
        raise RespostaInvalidaAPI(f"Cotação não positiva para {item['code']}-{item['codein']}")

    return {
        "par": f"{item['code']}-{item['codein']}",
        "nome": item["name"],
        "compra": bid,
        "venda": ask,
        "maxima": high,
        "minima": low,
        "spread": round(ask - bid, 6),
        "variacao_pct": float(item.get("pctChange", 0) or 0),
        "cotado_em": momento.isoformat(),
    }


def transformar_lista(itens):
    return [transformar(i) for i in itens]
