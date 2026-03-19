import os
import sys

# Ajuste este caminho para o seu usuario no PythonAnywhere.
project_home = "/home/seuusuario/gestao"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Variaveis de ambiente obrigatorias para o config.py.
# No PythonAnywhere, configure estas variaveis na aba 'Web' ou 'Environment' do seu dashboard.
# os.environ["SUPABASE_URL"] = "https://SEU-PROJETO.supabase.co"
# os.environ["SUPABASE_KEY"] = "sua-anon-key"
# os.environ["SECRET_KEY"] = "sua-chave-secreta"
os.environ["ENV"] = "production"

from app import app as application
