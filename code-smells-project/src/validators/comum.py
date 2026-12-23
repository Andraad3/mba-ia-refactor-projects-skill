import math

from src.constants import INTEIRO_MAXIMO
from src.errors import ValidationError


def exigir_objeto(dados, permitir_vazio=False):
    """Garante que o corpo é um objeto JSON."""
    if not isinstance(dados, dict) or (not dados and not permitir_vazio):
        raise ValidationError("Dados inválidos")
    return dados


def exigir_numero(valor, mensagem):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValidationError(mensagem)
    if isinstance(valor, int):
        if abs(valor) > INTEIRO_MAXIMO:
            raise ValidationError(mensagem)
    elif not math.isfinite(valor):
        raise ValidationError(mensagem)
    return valor


def exigir_inteiro_positivo(valor, mensagem):
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    if isinstance(valor, bool) or not isinstance(valor, int) or not 0 < valor <= INTEIRO_MAXIMO:
        raise ValidationError(mensagem)
    return valor


def exigir_id(valor, mensagem):
    """Aceita também o id em texto ("2"), que a API sempre aceitou."""
    if isinstance(valor, str) and valor.isascii() and valor.isdigit() and len(valor) <= len(str(INTEIRO_MAXIMO)):
        valor = int(valor)
    return exigir_inteiro_positivo(valor, mensagem)
