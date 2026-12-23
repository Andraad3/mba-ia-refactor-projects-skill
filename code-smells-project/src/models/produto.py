import json

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
COLUNAS = ", ".join(CAMPOS)


def _serializar(linha):
    return {campo: linha[campo] for campo in CAMPOS}


class ProdutoModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        return self.buscar()

    def buscar(self, termo="", categoria=None, preco_min=None, preco_max=None):
        condicoes, parametros = [], []
        if termo:
            condicoes.append("(nome LIKE ? OR descricao LIKE ?)")
            parametros += [f"%{termo}%"] * 2
        if categoria:
            condicoes.append("categoria = ?")
            parametros.append(categoria)
        if preco_min is not None:
            condicoes.append("preco >= ?")
            parametros.append(preco_min)
        if preco_max is not None:
            condicoes.append("preco <= ?")
            parametros.append(preco_max)

        filtro = f" WHERE {' AND '.join(condicoes)}" if condicoes else ""
        linhas = self._get_db().execute(f"SELECT {COLUNAS} FROM produtos{filtro} ORDER BY id", parametros)
        return [_serializar(linha) for linha in linhas]

    def obter(self, produto_id):
        linha = (
            self._get_db().execute(f"SELECT {COLUNAS} FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        )
        return _serializar(linha) if linha else None

    def obter_varios(self, produto_ids):
        """Retorna {id: produto} com uma única consulta."""
        linhas = self._get_db().execute(
            f"SELECT {COLUNAS} FROM produtos WHERE id IN (SELECT value FROM json_each(?))",
            (json.dumps(list(produto_ids)),),
        )
        return {linha["id"]: _serializar(linha) for linha in linhas}

    def criar(self, produto):
        cursor = self._get_db().execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria)"
            " VALUES (:nome, :descricao, :preco, :estoque, :categoria)",
            produto,
        )
        return cursor.lastrowid

    def atualizar(self, produto_id, produto):
        self._get_db().execute(
            "UPDATE produtos SET nome = :nome, descricao = :descricao, preco = :preco,"
            " estoque = :estoque, categoria = :categoria WHERE id = :id",
            {**produto, "id": produto_id},
        )

    def debitar_estoque(self, produto_id, quantidade):
        """Retorna False, sem alterar nada, se o estoque não for suficiente."""
        cursor = self._get_db().execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (quantidade, produto_id, quantidade),
        )
        return cursor.rowcount == 1

    def excluir(self, produto_id):
        self._get_db().execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
