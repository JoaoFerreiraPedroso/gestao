"""
repositories/transacao.py
-------------------------
Repositorio para a tabela `transacao`.
"""

from .base import SupabaseRepository


class TransacaoRepository(SupabaseRepository):

    table = "transacao"

    def list_por_mes(self, user_id, mes_referencia):
        return self.find(
            {
                "user_id":        f"eq.{user_id}",
                "mes_referencia": f"eq.{mes_referencia}",
            },
            order="data_pagamento.asc",
        )

    def list_por_ano(self, user_id, ano):
        """
        Busca TODAS as transacoes do ano em UMA unica chamada HTTP.
        Substitui 12 chamadas separadas no resumo anual.
        Filtra por mes_referencia entre 01/ANO e 12/ANO usando ilike.
        """
        return self.find(
            {
                "user_id":        f"eq.{user_id}",
                "mes_referencia": f"like.*/{ano}",
            },
            order="mes_referencia.asc,data_pagamento.asc",
        )

    def get_by_id(self, id, user_id):
        return self.find_one({"id": f"eq.{id}", "user_id": f"eq.{user_id}"})

    def ids_fixos_no_mes(self, user_id, mes_referencia):
        """Retorna os id_gasto_fixo ja lancados neste mes (evita duplicatas)."""
        registros = self.find({
            "user_id":        f"eq.{user_id}",
            "mes_referencia": f"eq.{mes_referencia}",
            "select":         "id_gasto_fixo",
        })
        return {r["id_gasto_fixo"] for r in registros if r.get("id_gasto_fixo")}

    def criar(self, dados):
        return self.insert(dados)[0]

    def inserir_varios(self, lista):
        return self.insert(lista)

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

    def toggle_pago(self, id, user_id):
        atual = self.get_by_id(id, user_id)
        if not atual:
            raise ValueError(f"Transacao {id} nao encontrada.")
        return self.atualizar(id, user_id, {"pago": not atual.get("pago", False)})

    def remover_por_fixo(self, id_gasto_fixo, user_id):
        self.delete({
            "id_gasto_fixo": f"eq.{id_gasto_fixo}",
            "user_id":       f"eq.{user_id}",
        })
