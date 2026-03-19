"""
services/bloco_service.py
--------------------------
Camada de servico para blocos e gastos fixos.
"""

from typing import Dict, List, Any, Optional
from repositories import BlocoRepository, GastoFixoRepository


class BlocoService:

    def __init__(self, access_token: Optional[str] = None) -> None:
        self._blocos = BlocoRepository(access_token)
        self._fixos  = GastoFixoRepository(access_token)

    # ── Blocos ─────────────────────────────────────────────────────────────────

    def listar(self, user_id: str) -> List[Dict[str, Any]]:
        return self._blocos.list_todos(user_id)

    def listar_ativos(self, user_id: str) -> List[Dict[str, Any]]:
        return self._blocos.list_ativos(user_id)

    def criar(self, user_id: str, nome: str, descricao: str, cor: str) -> Dict[str, Any]:
        ordem = self._blocos.proxima_ordem(user_id)
        return self._blocos.criar(user_id, nome, descricao, cor, ordem)

    def get(self, id: str, user_id: str) -> Dict[str, Any]:
        bloco = self._blocos.get_by_id(id, user_id)
        if not bloco:
            raise ValueError(f"Bloco {id} nao encontrado.")
        return bloco

    def atualizar(self, id: str, user_id: str, nome: str, descricao: str, cor: str) -> Dict[str, Any]:
        return self._blocos.atualizar(id, user_id, {
            "nome":      nome,
            "descricao": descricao,
            "cor":       cor,
        })

    def remover(self, id: str, user_id: str) -> None:
        self._blocos.remover(id, user_id)

    # ── Gastos Fixos ────────────────────────────────────────────────────────────

    def listar_fixos(self, user_id: str, blocos: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Retorna os gastos fixos enriquecidos com nome e cor do bloco.
        Usa mapa para lookup O(1).
        """
        mapa  = {b["id"]: b for b in blocos}
        fixos = self._fixos.list_todos(user_id)
        for f in fixos:
            bid            = f.get("bloco_id")
            f["bloco_nome"] = mapa[bid]["nome"] if bid and bid in mapa else "—"
            f["bloco_cor"]  = mapa[bid]["cor"]  if bid and bid in mapa else "#999"
        return fixos

    def criar_fixo(self, user_id: str, dados: Dict[str, Any]) -> Dict[str, Any]:
        return self._fixos.criar({**dados, "user_id": user_id, "ativo": True})

    def get_fixo(self, id: str, user_id: str) -> Dict[str, Any]:
        fixo = self._fixos.get_by_id(id, user_id)
        if not fixo:
            raise ValueError(f"Gasto fixo {id} nao encontrado.")
        return fixo

    def atualizar_fixo(self, id: str, user_id: str, dados: Dict[str, Any]) -> Dict[str, Any]:
        return self._fixos.atualizar(id, user_id, dados)

    def toggle_fixo(self, id: str, user_id: str) -> Dict[str, Any]:
        return self._fixos.toggle_ativo(id, user_id)

    def remover_fixo(self, id: str, user_id: str) -> None:
        self._fixos.remover(id, user_id)
