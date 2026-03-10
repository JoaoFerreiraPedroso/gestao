"""
services/recebivel_service.py
----------------------------
Camada de servico para recebimentos mensais (boletos a receber).
"""

from typing import Dict, Any, Optional
from repositories import RecebivelRepository


class RecebivelService:

    def __init__(self, access_token: Optional[str] = None) -> None:
        self._recebiveis = RecebivelRepository(access_token)

    def dados_mes(self, user_id: str, mes_referencia: str) -> Dict[str, Any]:
        recebiveis = self._recebiveis.list_por_mes(user_id, mes_referencia)

        total_previsto = sum(float(r.get("valor", 0) or 0) for r in recebiveis)
        total_recebido = sum(float(r.get("valor", 0) or 0) for r in recebiveis if r.get("recebido"))

        return {
            "recebiveis": recebiveis,
            "total_previsto_receber": total_previsto,
            "total_recebido_mes": total_recebido,
            "total_pendente_receber": total_previsto - total_recebido,
            "qtd_recebiveis": len(recebiveis),
        }

    def resumo_anual(self, user_id: str, ano: int) -> Dict[str, Any]:
        resumo = []
        total_recebido_ano = 0.0
        total_previsto_ano = 0.0

        for num_mes in range(1, 13):
            mes_str = f"{str(num_mes).zfill(2)}/{ano}"
            dados_mes = self.dados_mes(user_id, mes_str)

            total_previsto = dados_mes["total_previsto_receber"]
            total_recebido = dados_mes["total_recebido_mes"]
            total_pendente = dados_mes["total_pendente_receber"]

            total_recebido_ano += total_recebido
            total_previsto_ano += total_previsto

            resumo.append({
                "mes_str": mes_str,
                "recebido": total_recebido,
                "pendente_receber": total_pendente,
                "previsto_receber": total_previsto,
                "qtd_recebiveis": dados_mes["qtd_recebiveis"],
            })

        return {
            "meses_recebiveis": resumo,
            "total_recebido_ano": total_recebido_ano,
            "total_previsto_receber_ano": total_previsto_ano,
            "total_pendente_receber_ano": total_previsto_ano - total_recebido_ano,
        }

    def adicionar(self, user_id: str, mes_referencia: str, descricao: str, valor: float, empresa: str = "") -> Dict[str, Any]:
        if not descricao:
            raise ValueError("Descricao e obrigatoria.")
        if valor <= 0:
            raise ValueError("Valor deve ser maior que zero.")

        return self._recebiveis.criar({
            "user_id": user_id,
            "mes_referencia": mes_referencia,
            "descricao": descricao,
            "empresa": empresa or None,
            "valor": valor,
            "recebido": False,
        })

    def toggle_recebido(self, id: str, user_id: str) -> Dict[str, Any]:
        return self._recebiveis.toggle_recebido(id, user_id)

    def remover(self, id: str, user_id: str) -> None:
        self._recebiveis.remover(id, user_id)
