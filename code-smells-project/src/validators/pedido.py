from src.constants import STATUS_VALIDOS
from src.errors import ValidationError
from src.validators.comum import exigir_id, exigir_inteiro_positivo, exigir_objeto


def validar_pedido(dados):
    dados = exigir_objeto(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])

    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens inválidos")
    return exigir_id(usuario_id, "Usuario ID inválido"), [_validar_item(item) for item in itens]


def _validar_item(item):
    if not isinstance(item, dict):
        raise ValidationError("Itens inválidos")
    return {
        "produto_id": exigir_id(item.get("produto_id"), "Produto ID inválido"),
        "quantidade": exigir_inteiro_positivo(
            item.get("quantidade"), "Quantidade deve ser um inteiro maior que zero"
        ),
    }


def validar_status(dados):
    status = exigir_objeto(dados, permitir_vazio=True).get("status", "")
    if status not in STATUS_VALIDOS:
        raise ValidationError("Status inválido")
    return status
