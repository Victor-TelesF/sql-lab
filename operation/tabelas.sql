CREATE SCHEMA 

CREATE TABLE 'clientes' (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome_empresa VARCHAR(100) NOT NULL,
    setor varchar(50) NOT NULL,
    cidade varchar(80) NOT NULL,
    estado varchar(2) NOT NULL,
    data_cadastro DATE NOT NULL DEFAULT CURRENT_DATE,
    CONSTRAINT data_nao_futura CHECK (data_cadastro < CURRENT_DATE)
);


CREATE TABLE 'servicos' (

    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome_servico VARCHAR(250) NOT NULL,
    categoria VARCHAR(50) NOT NULL,
    preco_mensal NUMERIC(10,2) NOT NULL,
    custo_mensal NUMERIC(10,2),
    ativo BOOLEAN NOT NULL
);


CREATE TABLE 'contratos' (

    id BIGINT GENERATED ALWAYS IDENTITY PRIMARY KEY,
    id_cliente INTEGER,
    id_servico INTEGER,
    FOREIGN KEY (id_cliente) REFERENCES clientes(id) ON DELETE CASCADE,
    FOREIGN KEY (id_servico) REFERENCES servicos(id) ON DELETE CASCADE,
    data_inicio DATE NOT NULL,
    data_fim DATE,
    CONSTRAINT data_fim_validade CHECK (data_fim IS NULL OR data_fim >= data_inicio),
    status VARCHAR(20) NOT NULL
);


CREATE TABLE 'pagamentos' (

    id BIGINT GENERATED ALWAYS IDENTITY PRIMARY KEY,
    id_contrato INTEGER,
    FOREIGN KEY (id_contrato) REFERENCES contratos(id) ON DELETE CASCADE,
    data_vencimento DATE NOT NULL,
    data_pagamento DATE NOT NULL,
    valor NUMERIC(10,2) NOT NULL,
    status VARCHAR(20) NOT NULL

);

CREATE TABLE 'servidores' (

    id BIGINT GENERATED ALWAYS IDENTITY PRIMARY KEY,
    nome_servidor VARCHAR(80) NOT NULL,
    regiao VARCHAR(50) NOT NULL,
    capacidade_gb INTEGER NOT NULL,
    custo_mensal NUMERIC(10,2) NOT NULL,
    status VARCHAR(20) NOT NULL

);