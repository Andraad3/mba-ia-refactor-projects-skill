from src.errors import ValidationError
from src.validators.comum import exigir_objeto


def _textos_obrigatorios(dados, campos, mensagem_ausente):
    valores = [dados.get(campo, "") for campo in campos]
    if not all(valores):
        raise ValidationError(mensagem_ausente)
    for campo, valor in zip(campos, valores):
        if not isinstance(valor, str):
            raise ValidationError(f"Campo {campo} deve ser texto")
    return valores


def validar_usuario(dados):
    return _textos_obrigatorios(
        exigir_objeto(dados), ("nome", "email", "senha"), "Nome, email e senha são obrigatórios"
    )


def validar_login(dados):
    return _textos_obrigatorios(
        exigir_objeto(dados, permitir_vazio=True), ("email", "senha"), "Email e senha são obrigatórios"
    )
