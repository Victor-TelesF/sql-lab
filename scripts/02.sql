CREATE TABLE IF NOT EXISTS aluno (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS curso(
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL
);

SELECT * FROM aluno;

CREATE TABLE IF NOT EXISTS aluno_curso(
    aluno_id INTEGER,
    curso_id INTEGER,
    PRIMARY KEY (aluno_id, curso_id),
    FOREIGN KEY (aluno_id) REFERENCES aluno(id) ON DELETE CASCADE,
    FOREIGN KEY (curso_id) REFERENCES curso(id) ON DELETE CASCADE
);



SELECT * FROM aluno;
SELECT * FROM curso;

SELECT  aluno.nome AS "Nome do Aluno", curso.nome AS "Nome do Curso"
FROM aluno
JOIN aluno_curso ON aluno_curso.aluno_id = aluno.id
JOIN curso ON curso.id = aluno_curso.curso_id;


