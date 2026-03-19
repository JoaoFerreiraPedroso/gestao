"""
tests/test_services.py
-----------------------
Testes unitarios para os servicos e funcoes de dominio.

Como rodar:
    pip install pytest
    pytest tests/ -v

Nao precisa de servidor Flask nem de conexao com Supabase.
Os repositorios sao substituidos por objetos falsos (mocks).
"""

import pytest
from unittest.mock import MagicMock, patch

# Importa as funcoes puras — nao dependem de nada externo
from services.transacao_service import (
    montar_data,
    extrair_dia,
    formatar_mes,
    TransacaoService,
)


# =============================================================================
# Testes das funcoes puras (sem mock — sao completamente isoladas)
# =============================================================================

class TestMontarData:

    def test_data_simples(self):
        assert montar_data("03/2026", 15) == "2026-03-15"

    def test_dia_com_zero_a_esquerda(self):
        assert montar_data("01/2026", 5) == "2026-01-05"

    def test_dia_como_string(self):
        assert montar_data("12/2025", "8") == "2025-12-08"

    def test_ultimo_dia_do_mes(self):
        assert montar_data("02/2026", 28) == "2026-02-28"

    def test_primeiro_dia_do_mes(self):
        assert montar_data("06/2026", 1) == "2026-06-01"


class TestExtrairDia:

    def test_dia_normal(self):
        assert extrair_dia("2026-03-15") == 15

    def test_dia_com_zero(self):
        assert extrair_dia("2026-01-05") == 5

    def test_data_none(self):
        assert extrair_dia(None) == ""

    def test_data_vazia(self):
        assert extrair_dia("") == ""

    def test_data_invalida(self):
        # Nao deve explodir — deve retornar string vazia
        assert extrair_dia("data-invalida") == ""


class TestFormatarMes:

    def test_marco(self):
        assert formatar_mes("03/2026") == "Marco de 2026"

    def test_janeiro(self):
        assert formatar_mes("01/2025") == "Janeiro de 2025"

    def test_dezembro(self):
        assert formatar_mes("12/2024") == "Dezembro de 2024"

    def test_formato_invalido(self):
        # Nao deve explodir — deve retornar o valor original
        result = formatar_mes("invalido")
        assert result == "invalido"

    def test_todos_os_meses(self):
        meses = [
            "Janeiro", "Fevereiro", "Marco", "Abril",
            "Maio", "Junho", "Julho", "Agosto",
            "Setembro", "Outubro", "Novembro", "Dezembro"
        ]
        for i, nome in enumerate(meses, start=1):
            mes_str = f"{str(i).zfill(2)}/2026"
            assert nome in formatar_mes(mes_str)


# =============================================================================
# Testes do TransacaoService com repositorios falsos (mocks)
# =============================================================================
# Por que mocks? Porque nao queremos que os testes dependam da internet
# ou do Supabase. O mock substitui o repositorio por um objeto que
# retorna dados fixos que nos controlamos.

class TestMontarDashboard:

    def _fazer_service_com_mocks(self, blocos, transacoes):
        """
        Cria um TransacaoService com repositorios substituidos por mocks.
        Assim testamos apenas a logica de agrupamento, nao o banco de dados.
        """
        service = TransacaoService.__new__(TransacaoService)
        service._blocos = MagicMock()
        service._trans  = MagicMock()
        service._fixos  = MagicMock()

        service._blocos.list_ativos.return_value  = blocos
        service._trans.list_por_mes.return_value  = transacoes

        return service

    def test_soma_total_do_mes(self):
        blocos = [{"id": 1, "nome": "Casa", "cor": "#E8500A"}]
        transacoes = [
            {"bloco_id": 1, "valor": 100.0, "pago": True},
            {"bloco_id": 1, "valor": 200.0, "pago": False},
        ]
        svc    = self._fazer_service_com_mocks(blocos, transacoes)
        result = svc.montar_dashboard("user-123", "03/2026")

        assert result["total_mes"] == 300.0

    def test_total_pago_e_pendente(self):
        blocos = [{"id": 1, "nome": "Casa", "cor": "#E8500A"}]
        transacoes = [
            {"bloco_id": 1, "valor": 100.0, "pago": True},
            {"bloco_id": 1, "valor": 50.0,  "pago": True},
            {"bloco_id": 1, "valor": 200.0, "pago": False},
        ]
        svc    = self._fazer_service_com_mocks(blocos, transacoes)
        result = svc.montar_dashboard("user-123", "03/2026")

        assert result["total_pago"]     == 150.0
        assert result["total_pendente"] == 200.0

    def test_agrupa_transacoes_por_bloco(self):
        blocos = [
            {"id": 1, "nome": "Casa",    "cor": "#E8500A"},
            {"id": 2, "nome": "Pessoal", "cor": "#1D7A45"},
        ]
        transacoes = [
            {"bloco_id": 1, "valor": 500.0, "pago": False},
            {"bloco_id": 1, "valor": 100.0, "pago": True},
            {"bloco_id": 2, "valor": 80.0,  "pago": False},
        ]
        svc    = self._fazer_service_com_mocks(blocos, transacoes)
        result = svc.montar_dashboard("user-123", "03/2026")

        bloco_casa    = result["blocos"][0]
        bloco_pessoal = result["blocos"][1]

        assert len(bloco_casa["transacoes"])    == 2
        assert len(bloco_pessoal["transacoes"]) == 1
        assert bloco_casa["total"]              == 600.0
        assert bloco_pessoal["total"]           == 80.0

    def test_bloco_sem_transacoes(self):
        blocos     = [{"id": 1, "nome": "RH", "cor": "#5B21B6"}]
        transacoes = []  # nenhuma transacao no mes

        svc    = self._fazer_service_com_mocks(blocos, transacoes)
        result = svc.montar_dashboard("user-123", "03/2026")

        assert result["total_mes"]       == 0
        assert result["qtd_lancamentos"] == 0
        assert result["blocos"][0]["transacoes"] == []

    def test_sem_blocos(self):
        svc    = self._fazer_service_com_mocks([], [])
        result = svc.montar_dashboard("user-123", "03/2026")

        assert result["total_mes"]      == 0
        assert result["total_pago"]     == 0
        assert result["total_pendente"] == 0
        assert result["blocos"]         == []


class TestCarregarFixos:

    def test_nao_duplica_fixos_ja_carregados(self):
        """
        Se o fixo 1 ja foi carregado no mes, nao deve ser inserido de novo.
        """
        service = TransacaoService.__new__(TransacaoService)
        service._trans  = MagicMock()
        service._fixos  = MagicMock()
        service._blocos = MagicMock()

        # Fixos ativos: dois fixos
        service._fixos.list_ativos.return_value = [
            {"id": 1, "nome": "Aluguel",  "valor_padrao": 1200.0, "dia_vencimento": 5,  "categoria": "Moradia",  "bloco_id": 1},
            {"id": 2, "nome": "Internet", "valor_padrao": 100.0,  "dia_vencimento": 10, "categoria": "Moradia",  "bloco_id": 1},
        ]

        # Fixo 1 ja foi carregado no mes
        service._trans.ids_fixos_no_mes.return_value = {1}

        service.carregar_fixos("user-123", "03/2026")

        # inserir_varios deve ter sido chamado com apenas o fixo 2
        args = service._trans.inserir_varios.call_args[0][0]
        assert len(args) == 1
        assert args[0]["descricao"] == "Internet"

    def test_nao_insere_nada_se_todos_ja_carregados(self):
        service = TransacaoService.__new__(TransacaoService)
        service._trans  = MagicMock()
        service._fixos  = MagicMock()
        service._blocos = MagicMock()

        service._fixos.list_ativos.return_value     = [{"id": 1, "nome": "Aluguel", "valor_padrao": 1200.0, "dia_vencimento": 5, "categoria": "Moradia", "bloco_id": 1}]
        service._trans.ids_fixos_no_mes.return_value = {1}  # ja carregado

        qtd = service.carregar_fixos("user-123", "03/2026")

        service._trans.inserir_varios.assert_not_called()
        assert qtd == 0

    def test_retorna_quantidade_inserida(self):
        service = TransacaoService.__new__(TransacaoService)
        service._trans  = MagicMock()
        service._fixos  = MagicMock()
        service._blocos = MagicMock()

        service._fixos.list_ativos.return_value      = [
            {"id": 1, "nome": "Aluguel",  "valor_padrao": 1200.0, "dia_vencimento": 5,  "categoria": "Moradia", "bloco_id": 1},
            {"id": 2, "nome": "Internet", "valor_padrao": 100.0,  "dia_vencimento": 10, "categoria": "Moradia", "bloco_id": 1},
            {"id": 3, "nome": "Celular",  "valor_padrao": 80.0,   "dia_vencimento": 15, "categoria": "Outros",  "bloco_id": 2},
        ]
        service._trans.ids_fixos_no_mes.return_value = set()  # nenhum carregado ainda

        qtd = service.carregar_fixos("user-123", "03/2026")

        assert qtd == 3

    def test_monta_data_correta_ao_carregar(self):
        service = TransacaoService.__new__(TransacaoService)
        service._trans  = MagicMock()
        service._fixos  = MagicMock()
        service._blocos = MagicMock()

        service._fixos.list_ativos.return_value      = [
            {"id": 1, "nome": "Aluguel", "valor_padrao": 1200.0, "dia_vencimento": 5, "categoria": "Moradia", "bloco_id": 1},
        ]
        service._trans.ids_fixos_no_mes.return_value = set()

        service.carregar_fixos("user-123", "03/2026")

        args = service._trans.inserir_varios.call_args[0][0]
        assert args[0]["data_pagamento"] == "2026-03-05"
        assert args[0]["mes_referencia"] == "03/2026"
        assert args[0]["pago"]           == False
