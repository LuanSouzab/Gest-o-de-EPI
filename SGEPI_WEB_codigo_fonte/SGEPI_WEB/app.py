from datetime import date, datetime
from functools import wraps
import os
import sqlite3

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "sg epi.db".replace(" ", ""))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "troque-esta-chave-em-producao")
app.config["DATABASE"] = DB_PATH


def get_db():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            usuario TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL,
            perfil TEXT NOT NULL DEFAULT 'tecnico'
        );
        CREATE TABLE IF NOT EXISTS funcionarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf TEXT NOT NULL UNIQUE,
            setor TEXT NOT NULL,
            cargo TEXT NOT NULL,
            ativo INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS epis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            descricao TEXT NOT NULL,
            fabricante TEXT NOT NULL,
            numero_ca TEXT NOT NULL,
            validade_ca TEXT NOT NULL,
            quantidade INTEGER NOT NULL DEFAULT 0,
            ativo INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS entregas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            funcionario_id INTEGER NOT NULL,
            epi_id INTEGER NOT NULL,
            data_entrega TEXT NOT NULL,
            quantidade INTEGER NOT NULL DEFAULT 1,
            data_devolucao TEXT,
            status TEXT NOT NULL DEFAULT 'Entregue',
            observacao TEXT,
            usuario_id INTEGER,
            FOREIGN KEY(funcionario_id) REFERENCES funcionarios(id),
            FOREIGN KEY(epi_id) REFERENCES epis(id),
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        );
        """)
        user = db.execute("SELECT id FROM usuarios WHERE usuario = ?", ("admin",)).fetchone()
        if not user:
            db.execute(
                "INSERT INTO usuarios (nome, usuario, senha_hash, perfil) VALUES (?, ?, ?, ?)",
                ("Administrador", "admin", generate_password_hash("admin123"), "administrador")
            )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def ca_valido(validade):
    try:
        return date.fromisoformat(validade) >= date.today()
    except (TypeError, ValueError):
        return False


@app.route("/")
def index():
    if "usuario_id" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM usuarios WHERE usuario = ?", (usuario,)).fetchone()
        if user and check_password_hash(user["senha_hash"], senha):
            session.clear()
            session["usuario_id"] = user["id"]
            session["usuario_nome"] = user["nome"]
            session["perfil"] = user["perfil"]
            return redirect(url_for("dashboard"))
        flash("Usuário ou senha inválidos.", "erro")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sessão encerrada.", "sucesso")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as db:
        total_func = db.execute("SELECT COUNT(*) FROM funcionarios WHERE ativo=1").fetchone()[0]
        total_epis = db.execute("SELECT COUNT(*) FROM epis WHERE ativo=1").fetchone()[0]
        entregas_ativas = db.execute("SELECT COUNT(*) FROM entregas WHERE status='Entregue'").fetchone()[0]
        vencidos = db.execute("SELECT COUNT(*) FROM epis WHERE ativo=1 AND validade_ca < ?", (date.today().isoformat(),)).fetchone()[0]
        proximos = db.execute("""
            SELECT * FROM epis WHERE ativo=1 AND validade_ca >= ?
            AND validade_ca <= date(?, '+30 day') ORDER BY validade_ca
        """, (date.today().isoformat(), date.today().isoformat())).fetchall()
        recentes = db.execute("""
            SELECT e.id, f.nome AS funcionario, p.descricao AS epi, e.data_entrega, e.status
            FROM entregas e JOIN funcionarios f ON f.id=e.funcionario_id
            JOIN epis p ON p.id=e.epi_id ORDER BY e.id DESC LIMIT 6
        """).fetchall()
    return render_template("dashboard.html", total_func=total_func, total_epis=total_epis,
                           entregas_ativas=entregas_ativas, vencidos=vencidos,
                           proximos=proximos, recentes=recentes, hoje=date.today().isoformat())


@app.route("/funcionarios", methods=["GET", "POST"])
@login_required
def funcionarios():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        cpf = request.form.get("cpf", "").strip()
        setor = request.form.get("setor", "").strip()
        cargo = request.form.get("cargo", "").strip()
        if not all([nome, cpf, setor, cargo]):
            flash("Preencha todos os campos.", "erro")
        else:
            try:
                with get_db() as db:
                    db.execute("INSERT INTO funcionarios (nome, cpf, setor, cargo) VALUES (?, ?, ?, ?)",
                               (nome, cpf, setor, cargo))
                flash("Funcionário cadastrado com sucesso.", "sucesso")
            except sqlite3.IntegrityError:
                flash("Já existe um funcionário cadastrado com esse CPF.", "erro")
        return redirect(url_for("funcionarios"))
    with get_db() as db:
        lista = db.execute("SELECT * FROM funcionarios ORDER BY nome").fetchall()
    return render_template("funcionarios.html", funcionarios=lista)


@app.route("/funcionarios/<int:item_id>/excluir", methods=["POST"])
@login_required
def excluir_funcionario(item_id):
    with get_db() as db:
        db.execute("UPDATE funcionarios SET ativo=0 WHERE id=?", (item_id,))
    flash("Funcionário inativado. O histórico foi preservado.", "sucesso")
    return redirect(url_for("funcionarios"))


@app.route("/epis", methods=["GET", "POST"])
@login_required
def epis():
    if request.method == "POST":
        descricao = request.form.get("descricao", "").strip()
        fabricante = request.form.get("fabricante", "").strip()
        numero_ca = request.form.get("numero_ca", "").strip()
        validade = request.form.get("validade_ca", "").strip()
        quantidade = request.form.get("quantidade", "0").strip()
        try:
            quantidade = int(quantidade)
            if not all([descricao, fabricante, numero_ca, validade]) or quantidade < 0:
                raise ValueError
            date.fromisoformat(validade)
            with get_db() as db:
                db.execute("""INSERT INTO epis (descricao, fabricante, numero_ca, validade_ca, quantidade)
                              VALUES (?, ?, ?, ?, ?)""",
                           (descricao, fabricante, numero_ca, validade, quantidade))
            flash("EPI cadastrado com sucesso.", "sucesso")
        except (ValueError, sqlite3.IntegrityError):
            flash("Verifique os campos e informe uma data válida e quantidade não negativa.", "erro")
        return redirect(url_for("epis"))
    with get_db() as db:
        lista = db.execute("SELECT * FROM epis ORDER BY descricao").fetchall()
    return render_template("epis.html", epis=lista, hoje=date.today().isoformat())


@app.route("/epis/<int:item_id>/excluir", methods=["POST"])
@login_required
def excluir_epi(item_id):
    with get_db() as db:
        db.execute("UPDATE epis SET ativo=0 WHERE id=?", (item_id,))
    flash("EPI inativado. O histórico foi preservado.", "sucesso")
    return redirect(url_for("epis"))


@app.route("/entregas", methods=["GET", "POST"])
@login_required
def entregas():
    if request.method == "POST":
        funcionario_id = request.form.get("funcionario_id", type=int)
        epi_id = request.form.get("epi_id", type=int)
        quantidade = request.form.get("quantidade", type=int, default=1)
        observacao = request.form.get("observacao", "").strip()
        if not funcionario_id or not epi_id or not quantidade or quantidade < 1:
            flash("Selecione funcionário e EPI e informe uma quantidade válida.", "erro")
            return redirect(url_for("entregas"))
        with get_db() as db:
            funcionario = db.execute("SELECT * FROM funcionarios WHERE id=? AND ativo=1", (funcionario_id,)).fetchone()
            epi = db.execute("SELECT * FROM epis WHERE id=? AND ativo=1", (epi_id,)).fetchone()
            if not funcionario or not epi:
                flash("Funcionário ou EPI não encontrado/ativo.", "erro")
            elif not ca_valido(epi["validade_ca"]):
                flash("ENTREGA BLOQUEADA: o Certificado de Aprovação (CA) está vencido ou inválido.", "erro")
            elif epi["quantidade"] < quantidade:
                flash("Estoque insuficiente para a quantidade solicitada.", "erro")
            else:
                db.execute("""INSERT INTO entregas
                    (funcionario_id, epi_id, data_entrega, quantidade, status, observacao, usuario_id)
                    VALUES (?, ?, ?, ?, 'Entregue', ?, ?)""",
                    (funcionario_id, epi_id, date.today().isoformat(), quantidade, observacao, session["usuario_id"]))
                db.execute("UPDATE epis SET quantidade=quantidade-? WHERE id=?", (quantidade, epi_id))
                flash("Entrega registrada. A validação do CA foi concluída.", "sucesso")
        return redirect(url_for("entregas"))
    with get_db() as db:
        funcionarios_lista = db.execute("SELECT * FROM funcionarios WHERE ativo=1 ORDER BY nome").fetchall()
        epis_lista = db.execute("SELECT * FROM epis WHERE ativo=1 ORDER BY descricao").fetchall()
        registros = db.execute("""
            SELECT e.*, f.nome AS funcionario, p.descricao AS epi, p.numero_ca, p.validade_ca
            FROM entregas e JOIN funcionarios f ON f.id=e.funcionario_id
            JOIN epis p ON p.id=e.epi_id ORDER BY e.id DESC
        """).fetchall()
    return render_template("entregas.html", funcionarios=funcionarios_lista, epis=epis_lista, entregas=registros,
                           hoje=date.today().isoformat())


@app.route("/entregas/<int:item_id>/devolver", methods=["POST"])
@login_required
def devolver(item_id):
    with get_db() as db:
        registro = db.execute("SELECT * FROM entregas WHERE id=? AND status='Entregue'", (item_id,)).fetchone()
        if not registro:
            flash("Registro não encontrado ou já devolvido.", "erro")
        else:
            observacao = request.form.get("observacao", "").strip()
            danificado = request.form.get("danificado") == "on"
            novo_status = "Devolvido danificado" if danificado else "Devolvido"
            db.execute("""UPDATE entregas SET status=?, data_devolucao=?, observacao=?
                          WHERE id=?""", (novo_status, date.today().isoformat(), observacao or registro["observacao"], item_id))
            if not danificado:
                db.execute("UPDATE epis SET quantidade=quantidade+? WHERE id=?",
                           (registro["quantidade"], registro["epi_id"]))
            flash("Devolução danificada registrada; item não retornou ao estoque." if danificado else "Devolução registrada e estoque atualizado.", "sucesso")
    return redirect(url_for("entregas"))


@app.route("/historico")
@login_required
def historico():
    termo = request.args.get("q", "").strip()
    with get_db() as db:
        registros = db.execute("""
            SELECT e.*, f.nome AS funcionario, f.cpf, p.descricao AS epi, p.numero_ca
            FROM entregas e JOIN funcionarios f ON f.id=e.funcionario_id
            JOIN epis p ON p.id=e.epi_id
            WHERE f.nome LIKE ? OR p.descricao LIKE ? OR f.cpf LIKE ?
            ORDER BY e.id DESC
        """, (f"%{termo}%", f"%{termo}%", f"%{termo}%")).fetchall()
    return render_template("historico.html", registros=registros, termo=termo)


@app.route("/api/epi/<int:item_id>")
@login_required
def api_epi(item_id):
    with get_db() as db:
        epi = db.execute("SELECT id, descricao, numero_ca, validade_ca, quantidade FROM epis WHERE id=? AND ativo=1",
                         (item_id,)).fetchone()
    if not epi:
        return jsonify({"erro": "EPI não encontrado"}), 404
    data = dict(epi)
    data["ca_valido"] = ca_valido(data["validade_ca"])
    return jsonify(data)


@app.context_processor
def inject_globals():
    return {"ano_atual": date.today().year}


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
