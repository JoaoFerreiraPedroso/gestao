# Gestao Politran

Sistema de gestão financeira pessoal construído com **Python**, **Flask** e **Supabase**.

## 🚀 Funcionalidades

- **Dashboard Mensal**: Visualize seus gastos e recebimentos por mês.
- **Categorização**: Organize seus lançamentos por categorias.
- **Gastos Fixos**: Carregue seus gastos recorrentes automaticamente a cada mês.
- **Recebíveis**: Controle o que você tem a receber e marque como recebido.
- **Resumo Anual**: Gráficos e tabelas comparativas do seu desempenho financeiro anual.
- **Segurança**: Autenticação via Supabase Auth e proteção CSRF.

## 🛠️ Tecnologias Utilizadas

- **Backend**: Flask (Python)
- **Banco de Dados / Auth**: Supabase (PostgreSQL)
- **Frontend**: HTML5, Vanilla CSS, JavaScript
- **Deployment**: Suporte para Render e PythonAnywhere

## 💻 Configuração Local

1.  **Clone o repositório**:
    ```bash
    git clone https://github.com/seu-usuario/gestao-politran.git
    cd gestao-politran
    ```

2.  **Crie um ambiente virtual**:
    ```bash
    python -m venv venv
    source venv/bin/activate  # No Windows: venv\Scripts\activate
    ```

3.  **Instale as dependências**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure as variáveis de ambiente**:
    Copie o arquivo `.env.example` para `.env` e preencha com suas credenciais do Supabase:
    ```bash
    cp .env.example .env
    ```

5.  **Inicie o servidor**:
    ```bash
    python app.py
    ```

## 🌐 Deployment

### Render
O projeto já inclui um arquivo `render.yaml`. Basta conectar seu repositório ao Render e ele detectará as configurações automaticamente. Não esqueça de configurar os `envVars` no dashboard do Render.

### PythonAnywhere
Use o arquivo `pythonanywhere_wsgi.py` como base para a sua configuração WSGI.

## 📄 Licença

Este projeto está sob a licença [MIT](LICENSE).
