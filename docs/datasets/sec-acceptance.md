# Aceitação SEC EDGAR/XBRL · Apple e General Electric

> Registro histórico do recorte de 39 fatos anuais. Em 29/12/2026, o schema `sec` passou a ter todos os fatos dos mesmos quatro JSON. [Dicionário atual](sec.md)

Em 28 de novembro de 2026, o laboratório recebeu quatro JSON baixados pelo usuário. O piloto identificou os dois CIKs em ambos os produtos e encontrou no histórico recente todos os documentos necessários. O manifesto registra as URLs canônicas e o instante da importação local. Os SHA-256 abaixo identificam os bytes recebidos. O tráfego do navegador e o horário exato do download ficaram sem medição. [Guia de aquisição, acesso e reuso](sec-piloto.md)

Snapshot `9285be6aea5405132c6ca542eafb80c8f32c968822d3e0607918b4e6e54d4c76`.

| Produto e empresa | Bytes | SHA-256 |
|---|---:|---|
| Company Facts · GE | 6.167.993 | `95ed2ee4383e17c8c50ea84b475a90b8172dc9d1728a330787ec0b7fada60216` |
| Company Facts · Apple | 3.859.564 | `f085735b4d08fb116ade18d24247ffabe11df8eb52eae6556b165831f15ef1ad` |
| Submissions · GE | 165.718 | `ccdd390530217dcae9e98991533d72d2ee3fd3103c8f83b1010809f2efe02915` |
| Submissions · Apple | 164.799 | `11b7ed95c9b13eb0900649dc5ca9ff0a2736dd7bce7111761dcacae758ff45ad` |
| **Total** | **10.358.074** | |

## Cobertura observada

Os três indicadores cobrem os seis pares empresa–exercício em suas entregas originais. As versões posteriores elevam o total de 18 valores originais para 39 observações em sete relatórios. Todos são 10-K. Os históricos recentes de Submissions bastaram para cruzar cada ocorrência, inclusive as comparações trazidas pelo relatório da Apple entregue em outubro de 2025.

| Empresa | Relatórios | Observações | Comparações consecutivas com valor igual | Comparações consecutivas com valor alterado |
|---|---:|---:|---:|---:|
| Apple | 4 | 22 | 13 | 0 |
| General Electric | 3 | 17 | 2 | 6 |

As comparações respeitam empresa, conceito, unidade e datas do fato. As três séries da GE para 2024 têm apenas uma observação até o limite de entrega. Esse limite e a seleção de formulários restringem o que se pode afirmar sobre republicações. O recorte usa o histórico disponível nos arquivos recebidos em 2026. Os retratos por data representam as datas de entrega ali registradas. [Dicionário](sec.md)

## Espaço

| Componente | Bytes |
|---|---:|
| Quatro originais mantidos na inbox | 10.358.074 |
| Snapshot com manifesto | 10.359.589 |
| Tabelas SEC, incluindo TOAST | 32.768 |
| Índices das tabelas SEC | 32.768 |
| **Persistência adicional desses componentes** | **20.783.199** |

A aquisição escreve a cópia candidata em diretório temporário e a promove por renomeação. A diferença entre posições de WAL do cluster na janela observada em torno da primeira publicação foi de 306.312 bytes. O contador acumulado de bytes em arquivos temporários do banco de estudo permaneceu em 3.675.097.048 nessa janela. Esse contador registra escrita temporária contabilizada pelo PostgreSQL e não mede o pico em RAM ou o tamanho de relações temporárias. A instalação não criou backups. Os testes de falha usam volume e cópias descartáveis, separados dos valores de persistência acima.

## Verificações executadas

A CLI importou, publicou e validou o snapshot com a rede isolada por `unshare -Urn`. A cópia imutável e a inbox coincidiram byte a byte nos quatro arquivos. Uma leitura independente de Company Facts e Submissions reconstruiu as 39 observações e comparou todos os campos com o PostgreSQL 17.12, inclusive os valores decimais, as datas de início e os documentos de origem.

A suíte integrada passou com o mesmo isolamento de rede. Confrontou a publicação com os requisitos dos desafios, repetiu a carga conservando o instante original e reproduziu o snapshot e as linhas em um PostgreSQL descartável. A tentativa de substituir essa versão por outra com um fato duplicado falhou na chave primária e a transação preservou os dados e o manifesto anteriores. ComCat, NYC TLC, Argo, EIA-930, SDSS, Gaia e os oito domínios sintéticos passaram na mesma execução. Os quatro testes unitários de geradores também passaram. [Suíte integrada](../../tests/real_data_acceptance.py) · [Comandos](operations.md#verificar-as-fontes-instaladas)

Os índices de desafios conferiram **150 sintéticos e 28 reais**, incluindo os quatro novos enunciados de finanças. [Desafios SEC](../../challenges/real/README.md#finanças--sec-edgarxbrl)
