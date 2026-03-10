import logging

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
import requests as http
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from functools import wraps

import config
from services import TransacaoService, BlocoService, RecebivelService
from services.transacao_service import formatar_mes

from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# ── Inicializacao ──────────────────────────────────────────────────────────────

app = Flask(__name__, static_folder="css", static_url_path="/css")
app.secret_key                           = config.SECRET_KEY
app.config["WTF_CSRF_TIME_LIMIT"]        = 3600
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=2)

# Sessao segura: cookie so vai em HTTPS em producao
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"]   = (config.ENV == "production")

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

csrf    = CSRFProtect(app)
limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["200 per hour"])


# ── Headers de seguranca (sem Talisman — controle total) ──────────────────────

@app.after_request
def security_and_cache(response):
    # Headers de seguranca em todas as respostas
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"]        = "SAMEORIGIN"
    response.headers["Referrer-Policy"]        = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"]     = "geolocation=(), camera=(), microphone=()"

    # HSTS apenas em producao (HTTPS)
    if config.ENV == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    # Cache: agressivo para estaticos, nenhum para HTML
    if request.path.startswith("/css/") or request.path.startswith("/static/"):
        response.headers["Cache-Control"] = "public, max-age=604800, immutable"
    elif response.content_type and "html" in response.content_type:
        response.headers["Cache-Control"] = "no-store"

    return response


# ── Helpers ────────────────────────────────────────────────────────────────────

def get_token():
    return session.get("access_token")

def get_user_id():
    return session["user_id"]

def get_mes():
    mes = request.args.get("mes") or request.form.get("mes")
    if not mes:
        mes = datetime.now().strftime("%m/%Y")
    return mes

def validar_email(email: str) -> bool:
    """Valida formato basico de email."""
    return email and "@" in email and len(email) >= 5

def validar_senha(senha: str) -> tuple[bool, str]:
    """Valida forca da senha. Retorna (valida, mensagem_erro)."""
    if not senha:
        return False, "Senha nao pode ser vazia."
    if len(senha) < 6:
        return False, "A senha deve ter pelo menos 6 caracteres."
    return True, ""

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        session.modified = True
        return f(*args, **kwargs)
    return decorated


# ── Auth ───────────────────────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    
    email = request.form.get("email", "").strip()
    senha = request.form.get("senha", "")
    
    # Validações de entrada
    if not validar_email(email) or not senha:
        logger.warning(f"Tentativa de login com dados invalidos - email: {email}")
        return render_template("login.html", erro="E-mail valido e senha sao obrigatorios.")
    
    logger.info(f"Tentativa de login para: {email}")
    
    try:
        resp = http.post(
            config.URL_AUTH_SIGNIN,
            headers={"apikey": config.SUPABASE_ANON_KEY, "Content-Type": "application/json"},
            json={"email": email, "password": senha},
            timeout=10,
        )
    except Exception as e:
        logger.error(f"Erro de conexao com Supabase no login: {e}")
        return render_template("login.html", erro="Erro de conexao. Tente novamente.")
    
    if resp.status_code in (200, 201):
        d = resp.json()
        u = d.get("user") or d.get("data", {}).get("user")
        
        if d.get("access_token") and u:
            session.permanent       = True
            session["user_id"]      = u.get("id")
            session["user_email"]   = u.get("email")
            session["access_token"] = d.get("access_token")
            logger.info(f"Login bem-sucedido para: {email}")
            return redirect(url_for("index"))
            
    erro = None
    try:
        erro = resp.json().get("error_description") or resp.json().get("message") or "Credenciais invalidas."
    except Exception as e:
        logger.error(f"Erro ao parsear response no login: {e}")
        erro = "Credenciais invalidas."
    
    logger.warning(f"Falha de login para: {email}")
    return render_template("login.html", erro=erro)


@app.route("/register", methods=["GET", "POST"])
@limiter.limit("3 per minute", methods=["POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")
    
    email    = request.form.get("email", "").strip()
    senha    = request.form.get("senha", "")
    confirma = request.form.get("confirma_senha", "")
    
    # Validações de entrada
    if not validar_email(email) or not senha or not confirma:
        logger.warning(f"Tentativa de registro com dados incompletos - email: {email}")
        return render_template("register.html", erro="E-mail valido e senhas sao obrigatorios.")
    
    if senha != confirma:
        logger.warning(f"Registro falhou para {email}: senhas nao coincidem")
        return render_template("register.html", erro="As senhas nao coincidem.")
    
    valida, msg = validar_senha(senha)
    if not valida:
        logger.warning(f"Registro falhou para {email}: {msg}")
        return render_template("register.html", erro=msg)
    
    logger.info(f"Tentativa de registro para: {email}")
    
    try:
        resp = http.post(
            config.URL_AUTH_SIGNUP,
            headers={"apikey": config.SUPABASE_ANON_KEY, "Content-Type": "application/json"},
            json={"email": email, "password": senha},
            timeout=10,
        )
    except Exception as e:
        logger.error(f"Erro de conexao com Supabase no registro: {e}")
        return render_template("register.html", erro="Erro de conexao. Tente novamente.")
    
    if resp.status_code in (200, 201):
        d = resp.json()
        u = d.get("user") or d.get("data", {}).get("user")
        if d.get("access_token") and u:
            session.permanent       = True
            session["user_id"]      = u["id"]
            session["user_email"]   = u["email"]
            session["access_token"] = d["access_token"]
            logger.info(f"Registro bem-sucedido para: {email}")
            flash("Conta criada com sucesso! Bem-vindo.", "sucesso")
            return redirect(url_for("index"))
        if u and u.get("id"):
            logger.info(f"Registro pendente de confirmacao para: {email}")
            return render_template("register.html",
                sucesso=f"Conta criada! Verifique seu e-mail ({email}) para confirmar antes de entrar."
            )
    
    erro = None
    try:
        d    = resp.json()
        erro = d.get("msg") or d.get("error_description") or d.get("message") or "Erro ao criar conta."
    except Exception as e:
        logger.error(f"Erro ao parsear response no registro: {e}")
        erro = f"Erro {resp.status_code}. Tente novamente."
    
    logger.warning(f"Falha de registro para: {email}")
    return render_template("register.html", erro=erro)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ── Dashboard ──────────────────────────────────────────────────────────────────

@app.route("/")
@login_required
def index():
    mes_str = get_mes()
    try:
        data_mes = datetime.strptime(mes_str, "%m/%Y")
    except ValueError:
        data_mes = datetime.now()
        mes_str  = data_mes.strftime("%m/%Y")
    svc           = TransacaoService(get_token())
    recebivel_svc = RecebivelService(get_token())
    data          = svc.montar_dashboard(get_user_id(), mes_str)
    try:
        data_receb = recebivel_svc.dados_mes(get_user_id(), mes_str)
    except RuntimeError as e:
        logger.error(f"Erro ao buscar recebiveis (tabela pode nao existir): {e}")
        data_receb = {
            "recebiveis": [],
            "total_previsto_receber": 0.0,
            "total_recebido_mes": 0.0,
            "total_pendente_receber": 0.0,
            "qtd_recebiveis": 0,
        }

    return render_template(
        "index.html",
        mes_atual      = mes_str,
        mes_atual_nome = formatar_mes(mes_str),
        mes_anterior   = (data_mes - relativedelta(months=1)).strftime("%m/%Y"),
        mes_proximo    = (data_mes + relativedelta(months=1)).strftime("%m/%Y"),
        saldo_mes      = data_receb["total_recebido_mes"] - data["total_mes"],
        **data,
        **data_receb,
    )


@app.route("/recebiveis/add", methods=["POST"])
@login_required
def add_recebivel():
    f = request.form
    mes_referencia = f.get("mes_referencia") or get_mes()
    descricao = (f.get("descricao") or "").strip()
    empresa = (f.get("empresa") or "").strip()

    try:
        valor = float(f.get("valor") or 0)
    except (TypeError, ValueError):
        flash("Valor a receber invalido.", "info")
        return redirect(url_for("index", mes=mes_referencia))

    try:
        RecebivelService(get_token()).adicionar(
            get_user_id(),
            mes_referencia,
            descricao,
            valor,
            empresa,
        )
        flash("Recebimento adicionado com sucesso.", "sucesso")
    except ValueError as e:
        flash(str(e), "info")
    except RuntimeError as e:
        logger.error(f"Erro ao adicionar recebivel de {mes_referencia}: {e}")
        flash("Nao foi possivel adicionar o recebimento.", "info")

    return redirect(url_for("index", mes=mes_referencia))


@app.route("/recebiveis/toggle/<id>", methods=["POST"])
@login_required
def toggle_recebivel(id):
    mes_referencia = request.form.get("mes_referencia") or get_mes()

    try:
        RecebivelService(get_token()).toggle_recebido(id, get_user_id())
    except RuntimeError as e:
        logger.error(f"Erro ao atualizar status do recebivel {id}: {e}")
        flash("Nao foi possivel atualizar o recebimento.", "info")

    return redirect(url_for("index", mes=mes_referencia))


@app.route("/recebiveis/delete/<id>", methods=["POST"])
@login_required
def delete_recebivel(id):
    mes_referencia = request.form.get("mes_referencia") or get_mes()

    try:
        RecebivelService(get_token()).remover(id, get_user_id())
        flash("Recebimento removido.", "sucesso")
    except RuntimeError as e:
        logger.error(f"Erro ao remover recebivel {id}: {e}")
        flash("Nao foi possivel remover o recebimento.", "info")

    return redirect(url_for("index", mes=mes_referencia))


# ── Resumo anual ───────────────────────────────────────────────────────────────

@app.route("/resumo")
@app.route("/resumo/<int:ano>")
@login_required
def resumo(ano=None):
    if ano is None:
        ano = datetime.now().year
    svc           = TransacaoService(get_token())
    recebivel_svc = RecebivelService(get_token())
    data          = svc.resumo_anual(get_user_id(), ano)
    try:
        data_receb = recebivel_svc.resumo_anual(get_user_id(), ano)
    except RuntimeError as e:
        logger.error(f"Erro ao buscar resumo anual de recebiveis: {e}")
        data_receb = {
            "meses_recebiveis": [
                {
                    "mes_str": f"{str(num_mes).zfill(2)}/{ano}",
                    "recebido": 0.0,
                    "pendente_receber": 0.0,
                    "previsto_receber": 0.0,
                    "qtd_recebiveis": 0,
                }
                for num_mes in range(1, 13)
            ],
            "total_recebido_ano": 0.0,
            "total_previsto_receber_ano": 0.0,
            "total_pendente_receber_ano": 0.0,
        }

    for idx, mes in enumerate(data["meses"]):
        receb_mes = data_receb["meses_recebiveis"][idx]
        mes["recebido_mes"] = receb_mes["recebido"]
        mes["previsto_receber"] = receb_mes["previsto_receber"]
        mes["pendente_receber"] = receb_mes["pendente_receber"]
        mes["saldo_mes"] = receb_mes["recebido"] - mes["total"]

    return render_template(
        "resumo.html",
        ano          = ano,
        ano_anterior = ano - 1,
        ano_proximo  = ano + 1,
        saldo_ano    = data_receb["total_recebido_ano"] - data["total_ano"],
        **data,
        **data_receb,
    )


# ── Transacoes ─────────────────────────────────────────────────────────────────

@app.route("/add_transacao", methods=["POST"])
@login_required
def add_transacao():
    f   = request.form
    svc = TransacaoService(get_token())
    svc.criar(
        user_id    = get_user_id(),
        mes_ref    = f["mes_referencia"],
        bloco_id   = f["bloco_id"],
        descricao  = f["descricao"].strip(),
        valor      = float(f["valor"]),
        dia        = int(f["dia_pagamento"]),
        categoria  = f["categoria"],
        observacao = f.get("observacao", "").strip(),
    )
    flash(f"Lancamento '{f['descricao']}' salvo com sucesso.", "sucesso")
    return redirect(url_for("index", mes=f["mes_referencia"]))


@app.route("/edit_transacao/<id>", methods=["GET"])
@login_required
def edit_transacao_form(id):
    svc       = TransacaoService(get_token())
    bloco_svc = BlocoService(get_token())
    return render_template(
        "edit_transacao.html",
        gasto  = svc.get_para_editar(id, get_user_id()),
        blocos = bloco_svc.listar_ativos(get_user_id()),
    )


@app.route("/edit_transacao/<id>", methods=["POST"])
@login_required
def edit_transacao(id):
    f = request.form
    mes_referencia = f.get("mes_referencia") or datetime.now().strftime("%m/%Y")
    descricao = (f.get("descricao") or "").strip()

    if not descricao:
        flash("Descricao do lancamento e obrigatoria.", "info")
        return redirect(url_for("edit_transacao_form", id=id))

    try:
        valor = float(f.get("valor") or 0)
        dia = int(f.get("dia_pagamento") or 1)
    except (ValueError, TypeError):
        flash("Valor ou dia de pagamento invalido.", "info")
        return redirect(url_for("edit_transacao_form", id=id))

    try:
        svc = TransacaoService(get_token())
        svc.atualizar(
            id=id,
            user_id=get_user_id(),
            mes_ref=mes_referencia,
            bloco_id=f.get("bloco_id") or None,
            descricao=descricao,
            valor=valor,
            dia=dia,
            categoria=f.get("categoria") or "Outros",
            observacao=(f.get("observacao") or "").strip(),
        )
        flash(f"Lancamento '{descricao}' atualizado.", "sucesso")
    except RuntimeError as e:
        logger.error(f"Erro ao editar lancamento {id}: {e}")
        flash("Nao foi possivel salvar a edicao do lancamento.", "info")

    return redirect(url_for("index", mes=mes_referencia))


@app.route("/delete_transacao/<id>", methods=["POST"])
@login_required
def delete_transacao(id):
    TransacaoService(get_token()).remover(id, get_user_id())
    flash("Lancamento removido.", "sucesso")
    return redirect(url_for("index", mes=request.form["mes_referencia"]))


@app.route("/toggle_pago/<id>", methods=["POST"])
@login_required
def toggle_pago(id):
    TransacaoService(get_token()).toggle_pago(id, get_user_id())
    return redirect(url_for("index", mes=request.form["mes_referencia"]))


@app.route("/carregar_fixos", methods=["POST"])
@login_required
def carregar_fixos():
    mes = request.form["mes"]
    qtd = TransacaoService(get_token()).carregar_fixos(get_user_id(), mes)
    if qtd > 0:
        flash(f"{qtd} gasto(s) fixo(s) carregado(s) com sucesso.", "sucesso")
    else:
        flash("Os gastos fixos deste mes ja foram carregados.", "info")
    return redirect(url_for("index", mes=mes))


# ── Gastos Fixos ───────────────────────────────────────────────────────────────

@app.route("/gastos_fixos")
@login_required
def gastos_fixos():
    svc    = BlocoService(get_token())
    blocos = svc.listar_ativos(get_user_id())
    fixos  = svc.listar_fixos(get_user_id(), blocos)
    return render_template("gastos_fixos.html", fixos=fixos, blocos=blocos)


@app.route("/gastos_fixos/add", methods=["POST"])
@login_required
def add_gasto_fixo():
    f   = request.form
    svc = BlocoService(get_token())
    svc.criar_fixo(get_user_id(), {
        "nome":           f["nome"].strip(),
        "valor_padrao":   float(f["valor_padrao"]),
        "dia_vencimento": int(f["dia_vencimento"]),
        "categoria":      f["categoria"],
        "bloco_id":       f.get("bloco_id") or None,
    })
    flash(f"Gasto fixo '{f['nome']}' cadastrado.", "sucesso")
    return redirect(url_for("gastos_fixos"))


@app.route("/gastos_fixos/edit/<id>", methods=["GET"])
@login_required
def edit_gasto_fixo_form(id):
    svc = BlocoService(get_token())
    return render_template(
        "edit_gasto_fixo.html",
        fixo   = svc.get_fixo(id, get_user_id()),
        blocos = svc.listar_ativos(get_user_id()),
    )


@app.route("/gastos_fixos/edit/<id>", methods=["POST"])
@login_required
def edit_gasto_fixo(id):
    f = request.form
    nome = (f.get("nome") or "").strip()

    if not nome:
        flash("Nome do gasto fixo e obrigatorio.", "info")
        return redirect(url_for("edit_gasto_fixo_form", id=id))

    try:
        valor_padrao = float(f.get("valor_padrao") or 0)
        dia_vencimento = int(f.get("dia_vencimento") or 1)
    except (ValueError, TypeError):
        flash("Valor padrao ou dia de vencimento invalido.", "info")
        return redirect(url_for("edit_gasto_fixo_form", id=id))

    try:
        svc = BlocoService(get_token())
        svc.atualizar_fixo(id, get_user_id(), {
            "nome":           nome,
            "valor_padrao":   valor_padrao,
            "dia_vencimento": dia_vencimento,
            "categoria":      f.get("categoria") or "Outros",
            "bloco_id":       f.get("bloco_id") or None,
        })
        flash(f"Gasto fixo '{nome}' atualizado.", "sucesso")
    except RuntimeError as e:
        logger.error(f"Erro ao editar gasto fixo {id}: {e}")
        flash("Nao foi possivel salvar a edicao do gasto fixo.", "info")

    return redirect(url_for("gastos_fixos"))


@app.route("/gastos_fixos/toggle/<id>", methods=["POST"])
@login_required
def toggle_gasto_fixo(id):
    BlocoService(get_token()).toggle_fixo(id, get_user_id())
    return redirect(url_for("gastos_fixos"))


@app.route("/gastos_fixos/delete/<id>", methods=["POST"])
@login_required
def delete_gasto_fixo(id):
    svc  = BlocoService(get_token())
    fixo = svc.get_fixo(id, get_user_id())
    nome = fixo.get("nome", "")
    TransacaoService(get_token()).remover_por_fixo(id, get_user_id())
    svc.remover_fixo(id, get_user_id())
    flash(f"Gasto fixo '{nome}' removido.", "sucesso")
    return redirect(url_for("gastos_fixos"))


# ── Blocos ─────────────────────────────────────────────────────────────────────

@app.route("/blocos")
@login_required
def blocos():
    return render_template(
        "blocos.html",
        blocos = BlocoService(get_token()).listar(get_user_id()),
        cores  = config.CORES_BLOCO,
    )


@app.route("/blocos/add", methods=["POST"])
@login_required
def add_bloco():
    f = request.form
    BlocoService(get_token()).criar(
        get_user_id(), f["nome"].strip(), f.get("descricao", "").strip(), f.get("cor", "#1A4F8B")
    )
    flash(f"Bloco '{f['nome']}' criado.", "sucesso")
    return redirect(url_for("blocos"))


@app.route("/blocos/edit/<id>", methods=["GET"])
@login_required
def edit_bloco_form(id):
    svc = BlocoService(get_token())
    return render_template(
        "edit_bloco.html",
        bloco = svc.get(id, get_user_id()),
        cores = config.CORES_BLOCO,
    )


@app.route("/blocos/edit/<id>", methods=["POST"])
@login_required
def edit_bloco(id):
    f = request.form
    nome = (f.get("nome") or "").strip()

    if not nome:
        flash("Nome do bloco e obrigatorio.", "info")
        return redirect(url_for("edit_bloco_form", id=id))

    try:
        BlocoService(get_token()).atualizar(
            id,
            get_user_id(),
            nome,
            (f.get("descricao") or "").strip(),
            f.get("cor", "#1A4F8B"),
        )
        flash(f"Bloco '{nome}' atualizado.", "sucesso")
    except RuntimeError as e:
        logger.error(f"Erro ao editar bloco {id}: {e}")
        flash("Nao foi possivel salvar a edicao do bloco.", "info")

    return redirect(url_for("blocos"))


@app.route("/blocos/delete/<id>", methods=["POST"])
@login_required
def delete_bloco(id):
    BlocoService(get_token()).remover(id, get_user_id())
    flash("Bloco removido.", "sucesso")
    return redirect(url_for("blocos"))


# ── Erros ──────────────────────────────────────────────────────────────────────

@app.errorhandler(429)
def rate_limit_handler(e):
    ip = request.remote_addr
    logger.warning(f"Rate limit acionado para IP: {ip}")
    return render_template("erro.html",
        mensagem="Muitas tentativas seguidas. Aguarde um minuto e tente novamente."
    ), 429

@app.errorhandler(Exception)
def handle_error(e):
    logger.error(f"Erro nao tratado: {str(e)}", exc_info=True)
    return render_template("erro.html", mensagem="Ocorreu um erro inesperado."), 500


if __name__ == "__main__":
    logger.info(f"Iniciando aplicacao em modo: {config.ENV}")
    app.run(debug=(config.ENV == "development"))
