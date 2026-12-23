from collections import Counter

from src.errors import NotFoundError, ValidationError


class PedidoService:
    def __init__(self, pedidos, produtos, usuarios, notificacoes, transacao):
        self._pedidos = pedidos
        self._produtos = produtos
        self._usuarios = usuarios
        self._notificacoes = notificacoes
        self._transacao = transacao

    def criar(self, usuario_id, itens):
        with self._transacao():
            itens_com_preco = self._conferir_itens(itens)
            if self._usuarios.obter(usuario_id) is None:
                raise ValidationError("Usuário não encontrado", incluir_sucesso=True)

            total = sum(item["preco_unitario"] * item["quantidade"] for item in itens_com_preco)
            for item in itens_com_preco:
                if not self._produtos.debitar_estoque(item["produto_id"], item["quantidade"]):
                    raise ValidationError("Estoque insuficiente", incluir_sucesso=True)
            pedido_id = self._pedidos.criar(usuario_id, total, itens_com_preco)

        self._notificacoes.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def atualizar_status(self, pedido_id, status):
        if not self._pedidos.atualizar_status(pedido_id, status):
            raise NotFoundError("Pedido não encontrado")
        self._notificacoes.status_alterado(pedido_id, status)

    def _conferir_itens(self, itens):
        produtos = self._produtos.obter_varios({item["produto_id"] for item in itens})
        solicitado = Counter()
        conferidos = []
        for item in itens:
            produto_id = item["produto_id"]
            produto = produtos.get(produto_id)
            if produto is None:
                raise ValidationError(f"Produto {produto_id} não encontrado", incluir_sucesso=True)
            # Soma as repetições: o mesmo produto pode aparecer em mais de um item.
            solicitado[produto_id] += item["quantidade"]
            if produto["estoque"] < solicitado[produto_id]:
                raise ValidationError(
                    f"Estoque insuficiente para {produto['nome']}", incluir_sucesso=True
                )
            conferidos.append({**item, "preco_unitario": produto["preco"]})
        return conferidos
