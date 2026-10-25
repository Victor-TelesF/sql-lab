-- A data-base é um parâmetro psycopg para distinguir tempo histórico de erro.
-- Regras temporais abaixo descrevem o cenário sintético documentado do projeto.
SELECT 'clientes.cadastro_futuro', count(*) FROM serv.clientes WHERE data_cadastro > %(as_of)s
UNION ALL SELECT 'clientes.uf_invalida', count(*) FROM serv.clientes
 WHERE estado NOT IN ('AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS','MG','PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC','SP','SE','TO')
UNION ALL SELECT 'clientes.cidade_uf_incoerente', count(*) FROM serv.clientes c
 JOIN (VALUES ('São Paulo','SP'),('Rio de Janeiro','RJ'),('Belo Horizonte','MG'),('Fortaleza','CE'),('Recife','PE'),('Curitiba','PR'),('Porto Alegre','RS'),('Brasília','DF'),('Salvador','BA'),('Manaus','AM'),('Goiânia','GO')) p(cidade,uf) USING(cidade) WHERE c.estado<>p.uf
UNION ALL SELECT 'contratos.inicio_antes_cadastro', count(*) FROM serv.contratos c JOIN serv.clientes cl ON cl.id=c.id_cliente WHERE c.data_inicio<cl.data_cadastro
UNION ALL SELECT 'contratos.inicio_futuro_cenario', count(*) FROM serv.contratos WHERE data_inicio>%(as_of)s
UNION ALL SELECT 'contratos.fim_futuro_cenario', count(*) FROM serv.contratos WHERE data_fim>%(as_of)s
UNION ALL SELECT 'contratos.cancelamento_cenario', count(*) FROM serv.contratos WHERE (status='cancelado')<>(data_fim IS NOT NULL)
UNION ALL SELECT 'pagamentos.vencimento_antes_inicio', count(*) FROM serv.pagamentos p JOIN serv.contratos c ON c.id=p.id_contrato WHERE p.data_vencimento<c.data_inicio
UNION ALL SELECT 'pagamentos.vencimento_apos_fim_cenario', count(*) FROM serv.pagamentos p JOIN serv.contratos c ON c.id=p.id_contrato WHERE p.data_vencimento>c.data_fim
UNION ALL SELECT 'pagamentos.pagamento_antes_inicio', count(*) FROM serv.pagamentos p JOIN serv.contratos c ON c.id=p.id_contrato WHERE p.data_pagamento<c.data_inicio
UNION ALL SELECT 'pagamentos.pagamento_futuro', count(*) FROM serv.pagamentos WHERE data_pagamento>%(as_of)s
UNION ALL SELECT 'pagamentos.atraso_sem_vencer', count(*) FROM serv.pagamentos WHERE status='atrasado' AND data_vencimento>=%(as_of)s
UNION ALL SELECT 'pagamentos.pendente_vencido', count(*) FROM serv.pagamentos WHERE status='pendente' AND data_vencimento<%(as_of)s
UNION ALL SELECT 'pagamentos.projecao_cenario', count(*) FROM serv.pagamentos WHERE data_vencimento>%(as_of)s::date+31;
