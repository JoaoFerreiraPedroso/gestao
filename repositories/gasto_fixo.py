"""
repositories/gasto_fixo.py
--------------------------
Repositorio para a tabela `gasto_fixo`.
"""

from .base import SupabaseRepository


class GastoFixoRepository(SupabaseRepository):

    table = "gasto_fixo"

    def list_todos(self, user_id):
        return self.find({"user_id": f"eq.{user_id}"}, order="nome.asc")

    def list_ativos(self, user_id):
        return self.find(
            {"user_id": f"eq.{user_id}", "ativo": "eq.true"},
            order="nome.asc",
        )

    def get_by_id(self, id, user_id):
        return self.find_one({"id": f"eq.{id}", "user_id": f"eq.{user_id}"})

    def criar(self, dados):
        return self.insert(dados)[0]

    def atualizar(self, id, user_id, dados):
        results = self.update(
            {"id": f"eq.{id}", "user_id": f"eq.{user_id}"},
            dados,
        )
        if isinstance(results, list):
            return results[0] if results else {}
        return results or {}

    def toggle_ativo(self, id, user_id):
        """Ativa ou desativa um gasto fixo."""
        atual = self.get_by_id(id, user_id)
        if not atual:
            raise ValueError(f"Gasto fixo {id} nao encontrado.")
        return self.atualizar(id, user_id, {"ativo": not atual.get("ativo", True)})

    def remover(self, id, user_id):
        self.delete({"id": f"eq.{id}", "user_id": f"eq.{user_id}"})
