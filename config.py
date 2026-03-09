"""
config.py
---------
Unica fonte de verdade para configuracao.
Variaveis de ambiente necessarias:
    SUPABASE_URL=https://xxxx.supabase.co
    SUPABASE_KEY=sb_publishable_xxxx
    SECRET_KEY=uma_chave_longa_e_aleatoria
    ENV=development|production
"""

import os
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env
load_dotenv()

SUPABASE_URL      = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_KEY")
SECRET_KEY        = os.environ.get("SECRET_KEY")
ENV               = os.environ.get("ENV", "development")

# Validação: garante que as variáveis críticas existem
if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise ValueError(
        "ERRO: SUPABASE_URL e SUPABASE_KEY devem estar definidos no arquivo .env"
    )

if not SECRET_KEY:
    raise ValueError(
        "ERRO: SECRET_KEY deve estar definido no arquivo .env"
    )

URL_BLOCO       = f"{SUPABASE_URL}/rest/v1/bloco"
URL_GASTO_FIXO  = f"{SUPABASE_URL}/rest/v1/gasto_fixo"
URL_TRANSACAO   = f"{SUPABASE_URL}/rest/v1/transacao"
URL_AUTH_SIGNUP = f"{SUPABASE_URL}/auth/v1/signup"
URL_AUTH_SIGNIN = f"{SUPABASE_URL}/auth/v1/token?grant_type=password"

MESES_PT = {
    1: "Janeiro",  2: "Fevereiro", 3: "Marco",    4: "Abril",
    5: "Maio",     6: "Junho",     7: "Julho",     8: "Agosto",
    9: "Setembro", 10: "Outubro",  11: "Novembro", 12: "Dezembro",
}

CATEGORIAS = [
    "Alimentacao", "Moradia", "Saude", "Transporte",
    "Lazer", "Educacao", "Despesa Fixa", "Outros",
]

CORES_BLOCO = [
    {"hex": "#1A4F8B", "nome": "Azul"},
    {"hex": "#1A6B3C", "nome": "Verde"},
    {"hex": "#C05000", "nome": "Laranja"},
    {"hex": "#5B21B6", "nome": "Roxo"},
    {"hex": "#C0392B", "nome": "Vermelho"},
    {"hex": "#92610A", "nome": "Dourado"},
    {"hex": "#374151", "nome": "Cinza"},
    {"hex": "#9D174D", "nome": "Rosa"},
]
