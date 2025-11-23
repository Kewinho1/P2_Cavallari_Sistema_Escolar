-- Apaga tabelas antigas se elas existirem
DROP TABLE IF EXISTS cadastro_1;
DROP TABLE IF EXISTS cadastro_2;
DROP TABLE IF EXISTS alunos_turmas;
DROP TABLE IF EXISTS professores_turmas;
DROP TABLE IF EXISTS notas;
DROP TABLE IF EXISTS faltas;
DROP TABLE IF EXISTS avisos;

-- Tabela de Usuários (Admin, Coordenador, Professor, Aluno)
CREATE TABLE cadastro_1 (
  id_ident INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  cargo TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  senha TEXT NOT NULL,
  cpf TEXT UNIQUE NOT NULL
);

-- Tabela de Disciplinas por Turma
CREATE TABLE cadastro_2 (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  disciplina TEXT NOT NULL,
  turma TEXT NOT NULL -- Ex: 'Turma 1', 'Turma 2', etc.
);

-- Tabela para associar um aluno a uma turma
CREATE TABLE alunos_turmas (
  aluno_id INTEGER NOT NULL,
  turma TEXT NOT NULL,
  FOREIGN KEY (aluno_id) REFERENCES cadastro_1 (id_ident)
);

-- Tabela para associar um professor a uma disciplina e turma
CREATE TABLE professores_turmas (
  professor_id INTEGER NOT NULL,
  disciplina TEXT NOT NULL,
  turma TEXT NOT NULL,
  FOREIGN KEY (professor_id) REFERENCES cadastro_1 (id_ident)
);

-- Tabela de Notas
CREATE TABLE notas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  aluno_id INTEGER NOT NULL,
  disciplina TEXT NOT NULL,
  nota REAL NOT NULL,
  FOREIGN KEY (aluno_id) REFERENCES cadastro_1 (id_ident),
  -- Garante que um aluno só pode ter UMA nota por disciplina
  UNIQUE(aluno_id, disciplina) 
);

-- Tabela de Faltas
CREATE TABLE faltas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  aluno_id INTEGER NOT NULL,
  disciplina TEXT NOT NULL,
  data TEXT NOT NULL, -- Formato 'AAAA-MM-DD'
  FOREIGN KEY (aluno_id) REFERENCES cadastro_1 (id_ident)
);

-- Tabela de Avisos
CREATE TABLE avisos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  turma TEXT NOT NULL, -- 'Turma 1', 'Turma 2', ou 'Geral'
  mensagem TEXT NOT NULL,
  data TEXT NOT NULL
);