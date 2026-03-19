"""
repositories/recebivel.py
------------------------
Repositorio para a tabela `recebivel`.
"""

from .base import SupabaseRepository


class RecebivelRepository(SupabaseRepository):

    table = "recebivel"

    def list_por_mes(self, user_id, mes_referencia):
        return self.find(
            {
                "user_id": f"eq.{user_id}",
                "mes_referencia": f"eq.{mes_referencia}",
            },
            order="created_at.asc",
        )

    def get_by_id(self, id, user_id):
        return self.find_one({"id": f"eq.{id}", "user_id": f"eq.{user_id}"})

    def criar(self, dados):
        return self.insert(dados)[0]

    def atualizar(self, id, user_id, dados):
        result = self.update(
            {"id": f"eq.{id}", "user_id": f"eq.{user_id}"},
            dados,
        )
        if isinstance(result, list):
            return result[0] if result else {}
        return result or {}

    def toggle_recebido(self, id, user_id):
        atual = self.get_by_id(id, user_id)
        if not atual:
            raise ValueError(f"Recebivel {id} nao encontrado.")
        return self.atualizar(id, user_id, {"recebido": not atual.get("recebido", False)})

    def remover(self, id, user_id):
        self.delete({"id": f"eq.{id}", "user_id": f"eq.{user_id}"})
