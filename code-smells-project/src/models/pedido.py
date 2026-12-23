from src.constants import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE

PRODUTO_EXCLUIDO = "Desconhecido"

CONSULTA_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.id AS produto_existente, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar(linhas):
    pedidos = {}
    for linha in linhas:
        pedido = pedidos.setdefault(
            linha["id"],
            {
                "id": linha["id"],
                "usuario_id": linha["usuario_id"],
                "status": linha["status"],
                "total": linha["total"],
                "criado_em": linha["criado_em"],
                "itens": [],
            },
        )
        if linha["item_id"] is not None:
            pedido["itens"].append(_serializar_item(linha))
    return list(pedidos.values())


def _serializar_item(linha):
    existe = linha["produto_existente"] is not None
    return {
        "produto_id": linha["produto_id"],
        "produto_nome": linha["produto_nome"] if existe else PRODUTO_EXCLUIDO,
        "quantidade": linha["quantidade"],
        "preco_unitario": linha["preco_unitario"],
    }


class PedidoModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        return _agrupar(self._get_db().execute(f"{CONSULTA_PEDIDOS} ORDER BY p.id, i.id"))

    def listar_por_usuario(self, usuario_id):
        return _agrupar(
            self._get_db().execute(
                f"{CONSULTA_PEDIDOS} WHERE p.usuario_id = ? ORDER BY p.id, i.id", (usuario_id,)
            )
        )

    def criar(self, usuario_id, total, itens):
        """Grava pedido e itens. Deve ser chamado dentro de uma transação."""
        db = self._get_db()
        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_PENDENTE, total),
        ).lastrowid
        db.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [
                (pedido_id, item["produto_id"], item["quantidade"], item["preco_unitario"])
                for item in itens
            ],
        )
        return pedido_id

    def atualizar_status(self, pedido_id, status):
        """Retorna False se o pedido não existir."""
        cursor = self._get_db().execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))
        return cursor.rowcount > 0

    def resumir(self):
        linha = (
            self._get_db()
            .execute(
                """
                SELECT COUNT(*) AS total_pedidos,
                       COALESCE(SUM(total), 0) AS faturamento,
                       COUNT(CASE WHEN status = ? THEN 1 END) AS pendentes,
                       COUNT(CASE WHEN status = ? THEN 1 END) AS aprovados,
                       COUNT(CASE WHEN status = ? THEN 1 END) AS cancelados
                FROM pedidos
                """,
                (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO),
            )
            .fetchone()
        )
        return dict(linha)
