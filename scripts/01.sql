CREATE TABLE IF NOT EXISTS aluno (
    id SERIAL,
    nome VARCHAR(255),
    observacao TEXT,
    idade INTEGER,
    dinheiro NUMERIC(10,2),
    altura REAL,
    ativo BOOLEAN,
    matriculado_em TIMESTAMP
);




SELECT * FROM aluno 
WHERE idade > 20
ORDER BY dinheiro DESC;

SELECT nome, idade, dinheiro, ativo FROM aluno
WHERE ativo = False
ORDER BY idade ASC;

SELECT nome, idade, dinheiro, ativo FROM aluno
WHERE ativo = True
ORDER BY idade ASC;


