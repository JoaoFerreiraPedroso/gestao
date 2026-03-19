"""
repositories/bloco.py
---------------------
Repositorio especifico para a tabela `bloco`.
"""

from .base import SupabaseRepository


class BlocoRepository(SupabaseRepository):

    table = "bloco"

    def list_ativos(self, user_id):
        return self.find(
            {"user_id": f"eq.{user_id}", "ativo": "eq.true"},
            order="ordem.asc,nome.asc",
        )

    def list_todos(self, user_id):
        return self.find(
            {"user_id": f"eq.{user_id}"},
            order="ordem.asc,nome.asc",
        )

    def get_by_id(self, id, user_id):
        return self.find_one({"id": f"eq.{id}", "user_id": f"eq.{user_id}"})

    def criar(self, user_id, nome, descricao, cor, ordem):
        return self.insert({
            "nome":      nome,
            "descricao": descricao,
            "cor":       cor,
            "ordem":     ordem,
            "ativo":     True,
            "user_id":   user_id,
        })[0]

    def atualizar(self, id, user_id, dados):
        results = self.update(
            {"id": f"eq.{id}", "user_id": f"eq.{user_id}"},
            dados,
        )
        if isinstance(results, list):
            return results[0] if results else {}
        return results or {}

    def remover(self, id, user_id):
        self.delete({"id": f"eq.{id}", "user_id": f"eq.{user_id}"})

    def proxima_ordem(self, user_id):
        todos = self.find({"user_id": f"eq.{user_id}"}, order="ordem.desc")
        if todos:
            return (todos[0].get("ordem") or 0) + 1
        return 1
