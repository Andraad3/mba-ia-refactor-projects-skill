from src.constants import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN
from src.errors import ValidationError
from src.validators.comum import exigir_numero, exigir_objeto

CAMPOS_OBRIGATORIOS = (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque"))


def validar_produto(dados):
    dados = exigir_objeto(dados)
    for campo, rotulo in CAMPOS_OBRIGATORIOS:
        if campo not in dados:
            raise ValidationError(f"{rotulo} é obrigatório")

    produto = {
        "nome": dados["nome"],
        "descricao": dados.get("descricao", ""),
        "preco": exigir_numero(dados["preco"], "Preço inválido"),
        "estoque": exigir_numero(dados["estoque"], "Estoque inválido"),
        "categoria": dados.get("categoria", CATEGORIA_PADRAO),
    }
    if produto["preco"] < 0:
        raise ValidationError("Preço não pode ser negativo")
    if produto["estoque"] < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if not isinstance(produto["nome"], str):
        raise ValidationError("Nome inválido")
    if len(produto["nome"]) < NOME_PRODUTO_MIN:
        raise ValidationError("Nome muito curto")
    if len(produto["nome"]) > NOME_PRODUTO_MAX:
        raise ValidationError("Nome muito longo")
    if not isinstance(produto["descricao"], str):
        raise ValidationError("Descrição inválida")
    if produto["categoria"] not in CATEGORIAS_VALIDAS:
        raise ValidationError(f"Categoria inválida. Válidas: {list(CATEGORIAS_VALIDAS)}")
    return produto


def validar_filtros(argumentos):
    return {
        "termo": argumentos.get("q", ""),
        "categoria": argumentos.get("categoria"),
        "preco_min": _preco_opcional(argumentos.get("preco_min"), "preco_min"),
        "preco_max": _preco_opcional(argumentos.get("preco_max"), "preco_max"),
    }


def _preco_opcional(texto, campo):
    if not texto:
        return None
    mensagem = f"{campo} deve ser um número"
    try:
        valor = float(texto)
    except ValueError as erro:
        raise ValidationError(mensagem) from erro
    return exigir_numero(valor, mensagem)
