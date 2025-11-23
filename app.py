import sqlite3
# Certifique-se de que 'flash' está importado
from flask import Flask, render_template, request, session, redirect, url_for, g, flash

# --- Configuração do App ---
app = Flask(__name__)
app.secret_key = 'superchavesecreta' 
DATABASE = 'escola.db'

# --- Funções de Ajuda do Banco de Dados ---
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

# --- Rotas Principais ---

@app.route('/')
def index():
    # Redireciona para o painel se já estiver logado
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    # Se não, vai para a tela de login
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']
        
        db = get_db()
        cur = db.cursor()
        cur.execute("SELECT * FROM cadastro_1 WHERE email = ? AND senha = ?", (email, senha))
        user = cur.fetchone()
        
        if user:
            # Armazena dados do usuário na sessão
            session['user_id'] = user['id_ident']
            session['user_nome'] = user['nome']
            session['user_cargo'] = user['cargo']
            return redirect(url_for('dashboard'))
        else:
            error = 'Email ou senha inválidos. Tente novamente.'
            
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    # Limpa todos os dados da sessão
    session.pop('user_id', None)
    session.pop('user_nome', None)
    session.pop('user_cargo', None)
    flash('Você saiu do sistema.', 'success')
    return redirect(url_for('login'))


# --- Rota do Painel (Dashboard) ---
@app.route('/dashboard')
def dashboard():
    # 1. Verifica se o usuário está logado
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # 2. Pega os dados da sessão
    cargo = session['user_cargo']
    user_id = session['user_id']
    db = get_db()
    cur = db.cursor()

    # 3. Lógica para ALUNO
    if cargo == 'aluno':
        cur.execute("SELECT turma FROM alunos_turmas WHERE aluno_id = ?", (user_id,))
        turma_aluno = cur.fetchone()
        
        if not turma_aluno:
             return "Erro: Aluno não matriculado em nenhuma turma."

        turma = turma_aluno['turma']

        cur.execute("SELECT * FROM notas WHERE aluno_id = ?", (user_id,))
        notas = cur.fetchall()
        
        cur.execute("SELECT * FROM faltas WHERE aluno_id = ?", (user_id,))
        faltas = cur.fetchall()
        
        cur.execute("SELECT * FROM cadastro_2 WHERE turma = ?", (turma,))
        disciplinas = cur.fetchall()
        
        cur.execute("SELECT * FROM avisos WHERE turma = ? OR turma = 'Geral'", (turma,))
        avisos = cur.fetchall()

        return render_template('dashboard_aluno.html', 
                               notas=notas, 
                               faltas=faltas, 
                               disciplinas=disciplinas, 
                               avisos=avisos)

    # 4. Lógica para PROFESSOR
    elif cargo == 'professor':
        cur.execute("SELECT DISTINCT turma, disciplina FROM professores_turmas WHERE professor_id = ?", (user_id,))
        minhas_turmas = cur.fetchall()
        return render_template('dashboard_professor.html', minhas_turmas=minhas_turmas)

    # 5. Lógica para COORDENADOR (a que atualizamos)

    elif cargo == 'coordenador':
        # 1. Buscar alunos (Adicionamos 'id_ident' na busca)
        cur.execute("SELECT id_ident, nome, cargo, email FROM cadastro_1 WHERE cargo = 'aluno'")
        alunos = cur.fetchall()
        
        # 2. Buscar professores (Adicionamos 'id_ident' na busca)
        cur.execute("SELECT id_ident, nome, cargo, email FROM cadastro_1 WHERE cargo = 'professor'")
        professores = cur.fetchall()
        
        # 3. Buscar listas para os menus do formulário
        cur.execute("SELECT DISTINCT turma FROM cadastro_2 ORDER BY turma")
        turmas = cur.fetchall()
        cur.execute("SELECT DISTINCT disciplina FROM cadastro_2 ORDER BY disciplina")
        disciplinas = cur.fetchall()

        return render_template('dashboard_coordenador.html', 
                               alunos=alunos, 
                               professores=professores,
                               turmas=turmas,
                               disciplinas=disciplinas)
    
    # 6. Fallback
    else:
        return "Cargo não reconhecido."


# --- ROTA NOVA PARA O FORMULÁRIO DO COORDENADOR ---
@app.route('/associar_professor', methods=['POST'])
def associar_professor():
    if 'user_cargo' not in session or session['user_cargo'] != 'coordenador':
        flash("Acesso não autorizado.", 'error')
        return redirect(url_for('login'))

    # Pega os dados vindos do formulário
    professor_id = request.form['professor_id']
    turma = request.form['turma']
    disciplina = request.form['disciplina']

    try:
        db = get_db()
        db.execute("INSERT INTO professores_turmas (professor_id, disciplina, turma) VALUES (?, ?, ?)",
                   (professor_id, disciplina, turma))
        # ESSENCIAL: Salva as mudanças no banco
        db.commit() 
        
        flash(f'Professor associado à {disciplina} da {turma} com sucesso!', 'success')
        
    except sqlite3.IntegrityError:
        # Isso acontece se você tentar inserir a mesma associação duas vezes
        flash("Erro: Essa associação (Professor + Turma + Disciplina) talvez já exista.", 'error')
    except Exception as e:
        flash(f"Ocorreu um erro inesperado: {e}", 'error')

    # Devolve o coordenador para o painel dele
    return redirect(url_for('dashboard'))

# --- ROTA SECRETA DO SUPER ADMIN ---
@app.route('/admin')
def secret_admin_dashboard():
    
    # 1. PROTEÇÃO: Verifica se está logado
    if 'user_id' not in session:
        flash("Você precisa fazer login primeiro.", 'error')
        return redirect(url_for('login'))

    # 2. PROTEÇÃO EXTRA: Verifica se é Coordenador 
    if session['user_cargo'] != 'coordenador':
        flash("Apenas coordenadores podem acessar o painel Super Admin.", 'error')
        return redirect(url_for('dashboard'))

    # 3. Lógica do Banco de Dados
    db = get_db()
    cur = db.cursor()
    
    # Busca todos os usuários
    cur.execute("SELECT * FROM cadastro_1 ORDER BY cargo, nome")
    todos_usuarios = cur.fetchall()
    
    # Busca todas as disciplinas
    cur.execute("SELECT * FROM cadastro_2 ORDER BY turma, disciplina")
    todas_disciplinas = cur.fetchall()
    
    # 4. Cálculos Estatísticos
    total_users = len(todos_usuarios)
    total_alunos = len([u for u in todos_usuarios if u['cargo'] == 'aluno'])
    total_profs = len([u for u in todos_usuarios if u['cargo'] == 'professor'])
    total_coords = len([u for u in todos_usuarios if u['cargo'] == 'coordenador'])

    # 5. O RETORNO FINAL (Onde estava o erro provavelmente)
    return render_template('dashboard_admin.html', 
                           usuarios=todos_usuarios, 
                           disciplinas=todas_disciplinas,
                           stats={
                               'total': total_users,
                               'alunos': total_alunos,
                               'profs': total_profs,
                               'coords': total_coords
                           })

# --- ROTA 1 (GET): MOSTRA O FORMULÁRIO DE NOTAS ---
@app.route('/lancar_notas/<turma>/<disciplina>')
def lancar_notas_form(turma, disciplina):
    # Segurança: Apenas professores podem acessar
    if 'user_cargo' not in session or session['user_cargo'] != 'professor':
        flash("Acesso não autorizado.", 'error')
        return redirect(url_for('login'))
        
    db = get_db()
    
    # 1. Buscar todos os alunos da turma
    sql_query = """
    SELECT u.id_ident, u.nome, n.nota as nota_atual
    FROM alunos_turmas at
    JOIN cadastro_1 u ON at.aluno_id = u.id_ident
    LEFT JOIN notas n ON u.id_ident = n.aluno_id AND n.disciplina = ?
    WHERE at.turma = ?
    ORDER BY u.nome
    """
    
    alunos_com_notas = db.execute(sql_query, (disciplina, turma)).fetchall()
    
    return render_template('lancar_notas.html', 
                           alunos_com_notas=alunos_com_notas, 
                           turma=turma, 
                           disciplina=disciplina)


# --- ROTA 2 (POST): SALVA AS NOTAS NO BANCO ---
@app.route('/salvar_notas', methods=['POST'])
def salvar_notas():
    # Segurança: Apenas professores podem acessar
    if 'user_cargo' not in session or session['user_cargo'] != 'professor':
        flash("Acesso não autorizado.", 'error')
        return redirect(url_for('login'))

    try:
        db = get_db()
        disciplina = request.form['disciplina']
        turma = request.form['turma']
        
        # Loop por todos os campos do formulário
        for campo_name, nota_valor in request.form.items():
            
            # Procuramos campos que começam com 'nota-' (ex: 'nota-1', 'nota-5')
            if campo_name.startswith('nota-'):
                
                # Pega o ID do aluno (o número depois do 'nota-')
                aluno_id = int(campo_name.split('-')[1])
                
                # Só salva se o professor digitou uma nota
                if nota_valor:
                    nota = float(nota_valor)
                    
                    # 1. Se a nota NÃO existe, ele INSERE.
                    # 2. Se a nota JÁ existe, ele SUBSTITUI (UPDATE).
                    db.execute("""
                        INSERT OR REPLACE INTO notas (aluno_id, disciplina, nota) 
                        VALUES (?, ?, ?)
                    """, (aluno_id, disciplina, nota))

        db.commit()
        flash("Notas salvas com sucesso!", 'success')
        
    except Exception as e:
        db.rollback() # Desfaz as mudanças se der erro
        flash(f"Erro ao salvar notas: {e}", 'error')

    # Devolve o professor para a página de onde ele veio
    return redirect(url_for('lancar_notas_form', turma=turma, disciplina=disciplina))

@app.route('/cadastrar_usuario', methods=['POST'])
def cadastrar_usuario():
    # Segurança: Apenas coordenadores
    if 'user_cargo' not in session or session['user_cargo'] != 'coordenador':
        flash("Acesso não autorizado.", 'error')
        return redirect(url_for('login'))

    # Pegando dados do formulário
    nome = request.form['nome']
    email = request.form['email']
    senha = request.form['senha']
    cpf = request.form['cpf']
    cargo = request.form['cargo']
    
    # Pegamos a turma (pode vir vazia se for professor)
    turma_escolhida = request.form.get('turma_aluno')

    try:
        db = get_db()
        # Usamos 'cursor' explicitamente para poder pegar o ID depois
        cur = db.cursor()
        
        # 1. Inserir na tabela de usuários
        cur.execute(
            "INSERT INTO cadastro_1 (nome, cargo, email, senha, cpf) VALUES (?, ?, ?, ?, ?)",
            (nome, cargo, email, senha, cpf)
        )
        
        # Pega o ID do usuário que acabamos de criar
        novo_id_usuario = cur.lastrowid

        # 2. Se for ALUNO, temos que vincular à turma
        if cargo == 'aluno':
            if turma_escolhida:
                cur.execute(
                    "INSERT INTO alunos_turmas (aluno_id, turma) VALUES (?, ?)",
                    (novo_id_usuario, turma_escolhida)
                )
            else:
                # Se esqueceu de selecionar a turma, desfaz tudo e avisa
                db.rollback()
                flash("Erro: Para cadastrar um Aluno, você PRECISA selecionar uma Turma.", 'error')
                return redirect(url_for('dashboard'))

        db.commit()
        flash(f"Usuário {nome} ({cargo}) cadastrado com sucesso!", 'success')
        
    except sqlite3.IntegrityError:
        flash("Erro: Já existe um usuário com este Email ou CPF.", 'error')
    except Exception as e:
        flash(f"Erro inesperado: {e}", 'error')

    return redirect(url_for('dashboard'))

# --- ROTA DE EXCLUSÃO (DELETE) ---
@app.route('/excluir_usuario/<int:id_ident>')
def excluir_usuario(id_ident):
    # 1. Segurança: Apenas coordenadores podem excluir
    if 'user_cargo' not in session or session['user_cargo'] != 'coordenador':
        flash("Permissão negada.", 'error')
        return redirect(url_for('dashboard'))

    # 2. Impede que o coordenador exclua a si mesmo (para não trancar o sistema)
    if id_ident == session['user_id']:
        flash("Você não pode excluir seu próprio usuário!", 'error')
        return redirect(url_for('dashboard'))

    try:
        db = get_db()
        # Remove das tabelas vinculadas primeiro (opcional, mas evita sujeira)
        db.execute("DELETE FROM alunos_turmas WHERE aluno_id = ?", (id_ident,))
        db.execute("DELETE FROM professores_turmas WHERE professor_id = ?", (id_ident,))
        db.execute("DELETE FROM notas WHERE aluno_id = ?", (id_ident,))
        
        # Remove o usuário principal
        db.execute("DELETE FROM cadastro_1 WHERE id_ident = ?", (id_ident,))
        db.commit()
        
        flash("Usuário excluído com sucesso.", 'success')
    except Exception as e:
        flash(f"Erro ao excluir: {e}", 'error')

    # Retorna para a página anterior (se veio do admin ou do dashboard)
    return redirect(request.referrer or url_for('dashboard'))


# --- ROTA DE EDIÇÃO (UPDATE) ---
@app.route('/editar_usuario/<int:id_ident>', methods=['GET', 'POST'])
def editar_usuario(id_ident):
    # 1. Segurança
    if 'user_cargo' not in session or session['user_cargo'] != 'coordenador':
        flash("Permissão negada.", 'error')
        return redirect(url_for('dashboard'))

    db = get_db()

    # SE FOR POST: Salvar as alterações
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        cpf = request.form['cpf']
        cargo = request.form['cargo']
        
        # Só atualiza a senha se o campo não estiver vazio
        nova_senha = request.form['senha']
        
        try:
            if nova_senha:
                # Atualiza com senha nova
                db.execute("""
                    UPDATE cadastro_1 
                    SET nome=?, email=?, cpf=?, cargo=?, senha=? 
                    WHERE id_ident=?
                """, (nome, email, cpf, cargo, nova_senha, id_ident))
            else:
                # Mantém a senha antiga
                db.execute("""
                    UPDATE cadastro_1 
                    SET nome=?, email=?, cpf=?, cargo=? 
                    WHERE id_ident=?
                """, (nome, email, cpf, cargo, id_ident))
                
            db.commit()
            flash(f"Dados de {nome} atualizados!", 'success')
            return redirect(url_for('dashboard'))
            
        except sqlite3.IntegrityError:
            flash("Erro: Email ou CPF já pertencem a outro usuário.", 'error')
        except Exception as e:
            flash(f"Erro: {e}", 'error')

    # SE FOR GET: Mostrar o formulário preenchido
    cur = db.cursor()
    cur.execute("SELECT * FROM cadastro_1 WHERE id_ident = ?", (id_ident,))
    usuario = cur.fetchone()
    
    if not usuario:
        flash("Usuário não encontrado.", 'error')
        return redirect(url_for('dashboard'))

    return render_template('editar_usuario.html', usuario=usuario)

# --- ROTA PARA MOSTRAR A TELA DE FALTAS ---
@app.route('/registrar_faltas/<turma>/<disciplina>')
def registrar_faltas_form(turma, disciplina):
    # Segurança
    if 'user_cargo' not in session or session['user_cargo'] != 'professor':
        flash("Acesso não autorizado.", 'error')
        return redirect(url_for('login'))
        
    db = get_db()
    # Busca apenas os alunos daquela turma
    query = """
    SELECT u.id_ident, u.nome
    FROM alunos_turmas at
    JOIN cadastro_1 u ON at.aluno_id = u.id_ident
    WHERE at.turma = ?
    ORDER BY u.nome
    """
    alunos = db.execute(query, (turma,)).fetchall()
    
    return render_template('registrar_faltas.html', 
                           alunos=alunos, 
                           turma=turma, 
                           disciplina=disciplina)


# --- ROTA PARA SALVAR AS FALTAS NO BANCO ---
@app.route('/salvar_faltas', methods=['POST'])
def salvar_faltas():
    # Segurança
    if 'user_cargo' not in session or session['user_cargo'] != 'professor':
        flash("Acesso não autorizado.", 'error')
        return redirect(url_for('login'))

    try:
        db = get_db()
        disciplina = request.form['disciplina']
        turma = request.form['turma']
        data = request.form['data']
        
        contador = 0
        
        # O HTML envia apenas os checkboxes marcados
        for campo_name in request.form:
            if campo_name.startswith('falta-'):
                # Extrai o ID do aluno do nome do campo (ex: 'falta-5' -> 5)
                aluno_id = int(campo_name.split('-')[1])
                
                # Insere a falta na tabela
                db.execute("INSERT INTO faltas (aluno_id, disciplina, data) VALUES (?, ?, ?)",
                           (aluno_id, disciplina, data))
                contador += 1

        db.commit()
        
        if contador > 0:
            flash(f"{contador} faltas registradas para o dia {data}.", 'success')
        else:
            flash(f"Nenhuma falta registrada para o dia {data} (Todos presentes).", 'success')
        
    except Exception as e:
        db.rollback()
        flash(f"Erro ao salvar faltas: {e}", 'error')

    return redirect(url_for('dashboard'))

# --- Roda o aplicativo ---
if __name__ == '__main__':
    app.run(debug=True)