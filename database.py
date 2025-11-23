import sqlite3

# Conecta ao banco de dados (vai criar o novo arquivo 'escola.db')
connection = sqlite3.connect('escola.db')

# Abre o arquivo schema.sql
with open('schema.sql') as f:
    connection.executescript(f.read())

# Cria um cursor
cur = connection.cursor()

# --- Inserindo Dados Iniciais ---
print("Inserindo dados de exemplo...")

# Inserir usuários de exemplo
cur.execute("INSERT INTO cadastro_1 (nome, cargo, email, senha, cpf) VALUES (?, ?, ?, ?, ?)",
            ('Aluno Exemplo', 'aluno', 'aluno@escola.com', 'senha123', '11122233344'))
cur.execute("INSERT INTO cadastro_1 (nome, cargo, email, senha, cpf) VALUES (?, ?, ?, ?, ?)",
            ('Professor Exemplo', 'professor', 'prof@escola.com', 'senha123', '22233344455'))
cur.execute("INSERT INTO cadastro_1 (nome, cargo, email, senha, cpf) VALUES (?, ?, ?, ?, ?)",
            ('Coordenador Exemplo', 'coordenador', 'coord@escola.com', 'senha123', '33344455566'))

# IDs: Aluno=1, Professor=2, Coordenador=3

# Inserir disciplinas
disciplinas_t1 = ['Mat', 'Fís', 'Quí', 'Bio', 'LP', 'Red', 'Filos', 'Hist', 'Geo']
disciplinas_t2 = ['Mat', 'Fís', 'Quí', 'Bio', 'LP', 'Red', 'Sociol', 'Hist', 'Geo']
disciplinas_t3 = ['Mat', 'Fís', 'Quí', 'Bio', 'LP', 'Red', 'Artes', 'Hist', 'Geo']

for disc in disciplinas_t1:
    cur.execute("INSERT INTO cadastro_2 (disciplina, turma) VALUES (?, ?)", (disc, 'Turma 1'))
for disc in disciplinas_t2:
    cur.execute("INSERT INTO cadastro_2 (disciplina, turma) VALUES (?, ?)", (disc, 'Turma 2'))
for disc in disciplinas_t3:
    cur.execute("INSERT INTO cadastro_2 (disciplina, turma) VALUES (?, ?)", (disc, 'Turma 3'))

# Associar o Aluno Exemplo (id 1) à Turma 1
cur.execute("INSERT INTO alunos_turmas (aluno_id, turma) VALUES (?, ?)", (1, 'Turma 1'))

# Associar o Professor Exemplo (id 2) a algumas turmas
cur.execute("INSERT INTO professores_turmas (professor_id, disciplina, turma) VALUES (?, ?, ?)",
            (2, 'Mat', 'Turma 1'))
cur.execute("INSERT INTO professores_turmas (professor_id, disciplina, turma) VALUES (?, ?, ?)",
            (2, 'Fís', 'Turma 1'))
cur.execute("INSERT INTO professores_turmas (professor_id, disciplina, turma) VALUES (?, ?, ?)",
            (2, 'Mat', 'Turma 2'))

# Inserir notas, faltas e avisos de exemplo
cur.execute("INSERT INTO notas (aluno_id, disciplina, nota) VALUES (?, ?, ?)", (1, 'Mat', 8.5))
cur.execute("INSERT INTO faltas (aluno_id, disciplina, data) VALUES (?, ?, ?)", (1, 'Hist', '2025-11-15'))
cur.execute("INSERT INTO avisos (turma, mensagem, data) VALUES (?, ?, ?)", ('Turma 1', 'Reunião de pais dia 20.', '2025-11-17'))


# Salva (commit) as mudanças e fecha a conexão
connection.commit()
connection.close()

print("Banco de dados 'escola.db' criado com sucesso.")