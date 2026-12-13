import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'chave_super_secreta_altere_aqui')
SENHA_ADMIN = os.environ.get('SENHA_ADMIN', 'admin123')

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
    colunas = [row['name'] for row in conn.execute("PRAGMA table_info(aulas)").fetchall()]
    if 'facebook_url' not in colunas:
        conn.execute('ALTER TABLE aulas ADD COLUMN facebook_url TEXT')
    if 'pdf_arquivo' not in colunas:
        conn.execute('ALTER TABLE aulas ADD COLUMN pdf_arquivo TEXT')
    conn.commit()
    conn.close()

init_db()

def extrair_youtube_id(url):
    if not url:
        return None
    url = url.strip()
    if 'v=' in url:
        return url.split('v=')[1].split('&')[0]
    elif 'youtu.be/' in url:
        return url.split('youtu.be/')[1].split('?')[0]
    elif '/embed/' in url:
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

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST' and 'senha' in request.form:
        if request.form['senha'] == SENHA_ADMIN:
            session['logado'] = True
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
    session.pop('logado', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)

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
    colunas = [row['name'] for row in conn.execute("PRAGMA table_info(aulas)").fetchall()]
    if 'facebook_url' not in colunas:
        conn.execute('ALTER TABLE aulas ADD COLUMN facebook_url TEXT')
    if 'pdf_arquivo' not in colunas:
        conn.execute('ALTER TABLE aulas ADD COLUMN pdf_arquivo TEXT')
    conn.commit()
    conn.close()

def extrair_youtube_id(url):
    if not url:
        return None
    url = url.strip()
    if 'v=' in url:
        return url.split('v=')[1].split('&')[0]
    elif 'youtu.be/' in url:
        return url.split('youtu.be/')[1].split('?')[0]
    elif '/embed/' in url:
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

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST' and 'senha' in request.form:
        if request.form['senha'] == SENHA_ADMIN:
            session['logado'] = True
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
    session.pop('logado', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
