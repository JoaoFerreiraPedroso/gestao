import os
import sys

# Ajuste este caminho para o seu usuario no PythonAnywhere.
project_home = "/home/seuusuario/gestao"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Variaveis de ambiente obrigatorias para o config.py.
os.environ["SUPABASE_URL"] = "https://SEU-PROJETO.supabase.co"
os.environ["SUPABASE_KEY"] = "sb_publishable_xxxxx"
os.environ["SECRET_KEY"] = "sua-chave-longa-e-aleatoria"
os.environ["ENV"] = "production"

from app import app as application
