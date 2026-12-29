import json
import os
import sqlite3
from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'chave_super_secreta_altere_aqui')

ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'mateusbravobaptista@gmail.com').strip().lower()
SENHA_ADMIN = os.environ.get('SENHA_ADMIN', 'admin123')
ADMIN_PASSWORD_HASH = os.environ.get('ADMIN_PASSWORD_HASH', '').strip()

DB_PATH = os.path.join(BASE_DIR, 'formacoes.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'pdfs')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS aulas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            categoria TEXT NOT NULL,
            conteudo TEXT NOT NULL,
            video_url TEXT,
            facebook_url TEXT,
            material_url TEXT,
            pdf_arquivo TEXT,
            data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS portal_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            payload TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    colunas = [row['name'] for row in conn.execute("PRAGMA table_info(aulas)").fetchall()]
    if 'facebook_url' not in colunas:
        conn.execute('ALTER TABLE aulas ADD COLUMN facebook_url TEXT')
    if 'pdf_arquivo' not in colunas:
        conn.execute('ALTER TABLE aulas ADD COLUMN pdf_arquivo TEXT')
    conn.commit()
    conn.close()


init_db()


@app.after_request
def add_no_cache_headers(response):
    if request.path == '/' or request.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response


def verificar_credenciais(email: str, password: str) -> bool:
    email_limpo = (email or '').strip().lower()
    if not email_limpo or not password:
        return False
    if email_limpo != ADMIN_EMAIL:
        return False
    if ADMIN_PASSWORD_HASH:
        return check_password_hash(ADMIN_PASSWORD_HASH, password)
    return password == SENHA_ADMIN


def extrair_youtube_id(url):
    if not url:
        return None
    url = url.strip()
    if 'v=' in url:
        return url.split('v=')[1].split('&')[0]
    if 'youtu.be/' in url:
        return url.split('youtu.be/')[1].split('?')[0]
    if '/embed/' in url:
        return url.split('/embed/')[1].split('?')[0]
    return None


@app.route('/')
def index():
    categoria = request.args.get('categoria')
    conn = get_db()
    if categoria:
        aulas = conn.execute('SELECT * FROM aulas WHERE categoria = ? ORDER BY id DESC', (categoria,)).fetchall()
    else:
        aulas = conn.execute('SELECT * FROM aulas ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('index.html', aulas=aulas, categoria_atual=categoria)


@app.route('/aula/<int:id>')
def ver_aula(id):
    conn = get_db()
    aula = conn.execute('SELECT * FROM aulas WHERE id = ?', (id,)).fetchone()
    conn.close()
    if not aula:
        return "Formação não encontrada", 404
    video_id = extrair_youtube_id(aula['video_url'])
    return render_template('aula.html', aula=aula, video_id=video_id)


@app.route('/pdfs/<filename>')
def baixar_pdf(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/api/admin/login', methods=['POST'])
def api_admin_login():
    data = request.get_json(silent=True) or {}
    email = data.get('email', '')
    password = data.get('password', '')
    role = data.get('role', 'Administrador')

    if verificar_credenciais(email, password):
        session['logado'] = True
        session['admin_email'] = email.strip().lower()
        session['admin_role'] = role
        return jsonify({'ok': True, 'email': session['admin_email'], 'role': role})

    return jsonify({'ok': False, 'error': 'E-mail ou palavra-passe incorretos.'}), 401


@app.route('/api/admin/logout', methods=['POST'])
def api_admin_logout():
    session.clear()
    return jsonify({'ok': True})


@app.route('/api/portal/state', methods=['GET', 'POST'])
def api_portal_state():
    conn = get_db()
    if request.method == 'GET':
        row = conn.execute('SELECT payload FROM portal_state WHERE id = 1').fetchone()
        conn.close()
        if not row:
            return jsonify({'ok': True, 'state': None})
        return jsonify({'ok': True, 'state': json.loads(row['payload'])})

    if not session.get('logado'):
        conn.close()
        return jsonify({'ok': False, 'error': 'Não autorizado.'}), 401

    data = request.get_json(silent=True) or {}
    state_obj = data.get('state')
    if not isinstance(state_obj, dict):
        conn.close()
        return jsonify({'ok': False, 'error': 'Payload inválido.'}), 400

    conn.execute('''
        INSERT INTO portal_state (id, payload, updated_at)
        VALUES (1, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE SET
            payload = excluded.payload,
            updated_at = CURRENT_TIMESTAMP
    ''', (json.dumps(state_obj, ensure_ascii=False),))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})


@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST' and 'senha' in request.form:
        email_form = request.form.get('email', ADMIN_EMAIL)
        if verificar_credenciais(email_form, request.form['senha']):
            session['logado'] = True
            session['admin_email'] = email_form.strip().lower()
        else:
            return render_template('admin.html', erro="Senha incorreta!")

    if not session.get('logado'):
        return render_template('admin.html')

    conn = get_db()
    if request.method == 'POST' and 'titulo' in request.form:
        titulo = request.form['titulo'].strip()
        categoria = request.form['categoria'].strip()
        conteudo = request.form['conteudo'].strip()
        video_url = request.form.get('video_url', '').strip()
        facebook_url = request.form.get('facebook_url', '').strip()
        material_url = request.form.get('material_url', '').strip()

        pdf_nome = None
        arquivo_pdf = request.files.get('pdf_file')
        if arquivo_pdf and arquivo_pdf.filename:
            nome_seguro = secure_filename(arquivo_pdf.filename)
            if nome_seguro.lower().endswith('.pdf'):
                arquivo_pdf.save(os.path.join(app.config['UPLOAD_FOLDER'], nome_seguro))
                pdf_nome = nome_seguro

        conn.execute('''
            INSERT INTO aulas (titulo, categoria, conteudo, video_url, facebook_url, material_url, pdf_arquivo)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (titulo, categoria, conteudo, video_url, facebook_url, material_url, pdf_nome))
        conn.commit()
        return redirect(url_for('admin'))

    aulas = conn.execute('SELECT * FROM aulas ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('admin.html', aulas=aulas)


@app.route('/deletar/<int:id>')
def deletar(id):
    if session.get('logado'):
        conn = get_db()
        conn.execute('DELETE FROM aulas WHERE id = ?', (id,))
        conn.commit()
        conn.close()
    return redirect(url_for('admin'))


@app.route('/sair')
def sair():
    session.clear()
    return redirect(url_for('index'))


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
