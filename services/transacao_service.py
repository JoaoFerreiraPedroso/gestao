"""
services/transacao_service.py
------------------------------
Camada de servico para transacoes.

Otimizacoes de performance:
- montar_dashboard: 2 chamadas HTTP (era 3)
- resumo_anual: 1 chamada HTTP (era 13)
"""

from datetime import datetime
from typing import Dict, List, Any, Optional
from repositories import TransacaoRepository, BlocoRepository, GastoFixoRepository
from config import MESES_PT


# ── Helpers de data ────────────────────────────────────────────────────────────

def montar_data(mes_referencia: str, dia: int) -> str:
    """Monta data ISO a partir de mes/ano e dia."""
    mes, ano = mes_referencia.split("/")
    return f"{ano}-{mes}-{str(dia).zfill(2)}"

def extrair_dia(data_iso: Optional[str]) -> int | str:
    """Extrai o dia de uma data ISO (YYYY-MM-DD)."""
    if not data_iso:
        return ""
    try:
        return int(data_iso.split("-")[2])
    except (IndexError, ValueError):
        return ""

def formatar_mes(mes_str: str) -> str:
    """Formata mes_str (MM/YYYY) para texto legivel."""
    try:
        mes, ano = mes_str.split("/")
        return f"{MESES_PT[int(mes)]} de {ano}"
    except Exception:
        return mes_str


# ── Service ────────────────────────────────────────────────────────────────────

class TransacaoService:

    def __init__(self, access_token: Optional[str] = None) -> None:
        self._trans  = TransacaoRepository(access_token)
        self._blocos = BlocoRepository(access_token)
        self._fixos  = GastoFixoRepository(access_token)

    def montar_dashboard(self, user_id: str, mes_str: str) -> Dict[str, Any]:
        """
        2 chamadas HTTP (era 3).
        Removida a busca de fixos inativos — fixos desativados
        nao geram novas transacoes, e as existentes sao removidas
        em cascata ao excluir o fixo. Nao ha necessidade de filtrar.
        """
        blocos     = self._blocos.list_ativos(user_id)
        transacoes = self._trans.list_por_mes(user_id, mes_str)

        por_bloco: Dict[str, List[Dict]] = {}
        for t in transacoes:
            por_bloco.setdefault(t.get("bloco_id"), []).append(t)

        for b in blocos:
            b["transacoes"] = por_bloco.get(b["id"], [])
            b["total"]      = sum(float(t.get("valor", 0)) for t in b["transacoes"])
            b["total_pago"] = sum(float(t.get("valor", 0)) for t in b["transacoes"] if t.get("pago"))
            b["total_pend"] = b["total"] - b["total_pago"]

        total_mes       = sum(b["total"]      for b in blocos)
        total_pago      = sum(b["total_pago"] for b in blocos)
        qtd_lancamentos = sum(len(b["transacoes"]) for b in blocos)

        return {
            "blocos":          blocos,
            "total_mes":       total_mes,
            "total_pago":      total_pago,
            "total_pendente":  total_mes - total_pago,
            "qtd_lancamentos": qtd_lancamentos,
        }

    def resumo_anual(self, user_id: str, ano: int) -> Dict[str, Any]:
        """
        1 chamada HTTP (era 13).
        Busca todas as transacoes do ano de uma vez e agrupa em Python.
        """
        todas = self._trans.list_por_ano(user_id, ano)

        # Agrupa por mes em Python — O(n), muito rapido
        por_mes: Dict[str, List[Dict]] = {}
        for t in todas:
            mes = t.get("mes_referencia")
            if mes:
                por_mes.setdefault(mes, []).append(t)

        resumo: List[Dict[str, Any]]    = []
        total_ano: float = 0.0

        for num_mes in range(1, 13):
            mes_str    = f"{str(num_mes).zfill(2)}/{ano}"
            transacoes = por_mes.get(mes_str, [])

            total    = sum(float(t.get("valor", 0)) for t in transacoes)
            pago     = sum(float(t.get("valor", 0)) for t in transacoes if t.get("pago"))
            pendente = total - pago
            total_ano += total

            resumo.append({
                "mes_str":   mes_str,
                "mes_nome":  MESES_PT[num_mes],
                "mes_num":   num_mes,
                "total":     total,
                "pago":      pago,
                "pendente":  pendente,
                "qtd":       len(transacoes),
                "tem_dados": len(transacoes) > 0,
            })

        return {"meses": resumo, "total_ano": total_ano}

    def criar(self, user_id: str, mes_ref: str, bloco_id: str, descricao: str, valor: float, dia: int, categoria: str, observacao: str = "") -> Dict[str, Any]:
        return self._trans.criar({
            "descricao":      descricao,
            "valor":          valor,
            "data_pagamento": montar_data(mes_ref, dia),
            "mes_referencia": mes_ref,
            "categoria":      categoria,
            "tipo":           "Avulso",
            "id_gasto_fixo":  None,
            "user_id":        user_id,
            "bloco_id":       bloco_id,
            "pago":           False,
            "observacao":     observacao or None,
        })

    def atualizar(self, id: str, user_id: str, mes_ref: str, bloco_id: str, descricao: str, valor: float, dia: int, categoria: str, observacao: str = "") -> Dict[str, Any]:
        return self._trans.atualizar(id, user_id, {
            "descricao":      descricao,
            "valor":          valor,
            "data_pagamento": montar_data(mes_ref, dia),
            "categoria":      categoria,
            "bloco_id":       bloco_id,
            "observacao":     observacao or None,
        })

    def remover(self, id: str, user_id: str) -> None:
        self._trans.remover(id, user_id)

    def remover_por_fixo(self, id_gasto_fixo: str, user_id: str) -> None:
        self._trans.remover_por_fixo(id_gasto_fixo, user_id)

    def toggle_pago(self, id: str, user_id: str) -> Dict[str, Any]:
        return self._trans.toggle_pago(id, user_id)

    def get_para_editar(self, id: str, user_id: str) -> Dict[str, Any]:
        t = self._trans.get_by_id(id, user_id)
        if not t:
            raise ValueError(f"Transacao {id} nao encontrada.")
        t["dia_pagamento"] = extrair_dia(t.get("data_pagamento"))
        t["mes_nome"]      = formatar_mes(t.get("mes_referencia", ""))
        return t

    def carregar_fixos(self, user_id: str, mes_str: str) -> int:
        fixos_ativos   = self._fixos.list_ativos(user_id)
        ids_existentes = self._trans.ids_fixos_no_mes(user_id, mes_str)

        novas: List[Dict[str, Any]] = [
            {
                "descricao":      fixo["nome"],
                "valor":          float(fixo.get("valor_padrao", 0)),
                "data_pagamento": montar_data(mes_str, fixo.get("dia_vencimento", 1)),
                "mes_referencia": mes_str,
                "categoria":      fixo.get("categoria"),
                "tipo":           "Fixo",
                "id_gasto_fixo":  fixo["id"],
                "user_id":        user_id,
                "bloco_id":       fixo.get("bloco_id"),
                "pago":           False,
                "observacao":     None,
            }
            for fixo in fixos_ativos
            if fixo["id"] not in ids_existentes
        ]

        if novas:
            self._trans.inserir_varios(novas)

        return len(novas)
