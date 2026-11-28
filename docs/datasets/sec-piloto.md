# Piloto SEC EDGAR/XBRL

O piloto usa Apple e General Electric para verificar se é possível seguir o mesmo fato financeiro ao longo de relatórios anuais sucessivos. A SEC permite acesso e reuso dos filings públicos. As APIs de leitura dispensam cadastro e chave. Para automação, a SEC pede identificação no `User-Agent` e publica o limite de dez requisições por segundo. [API EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) · [Reuso](https://www.sec.gov/about/webmaster-frequently-asked-questions) · [Acesso automatizado](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data)

## Baixar pelo navegador

Abra cada link e use **Salvar link como…** ou, se o navegador já exibir o JSON, **Ctrl+S**. Conserve o nome original em cada pasta. Os fatos financeiros e o histórico de documentos têm o mesmo nome para uma dada empresa. Se o navegador mostrar um erro 403, descarte a página de erro.

| Empresa | Fatos financeiros → `data/sec/inbox/companyfacts/` | Histórico de documentos → `data/sec/inbox/submissions/` |
|---|---|---|
| Apple | [CIK0000320193.json](https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json) | [CIK0000320193.json](https://data.sec.gov/submissions/CIK0000320193.json) |
| General Electric | [CIK0000040545.json](https://data.sec.gov/api/xbrl/companyfacts/CIK0000040545.json) | [CIK0000040545.json](https://data.sec.gov/submissions/CIK0000040545.json) |

As pastas são relativas à raiz do SQL Lab. Guarde a data do download junto com a origem, pois a SEC atualiza esses JSON. Os arquivos de fatos contêm `facts` e os de histórico contêm `filings`. Se o histórico recente for insuficiente, o piloto deve consultar `filings.files` e identificar pelo nome e intervalo de datas quais partes históricas faltam.

Se o navegador também receber 403, a SEC oferece os arquivos oficiais [companyfacts.zip](https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip) e [submissions.zip](https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip). São pacotes de todas as empresas, atualizados a cada noite. Confira o tamanho antes de baixar e extraia apenas os dois JSON indicados de cada pacote para as respectivas pastas. Registre o ZIP de origem caso use essa distribuição.

## Registro inicial do piloto em 28 de novembro de 2026

Os quatro arquivos chegaram após a tentativa automatizada descrita abaixo. O [relatório de aceitação](sec-acceptance.md) registra a cobertura, os checksums e o espaço medido.

A consulta automatizada ao Company Facts da Apple recebeu HTTP 403 com a mensagem “Your Request Originates from an Undeclared Automated Tool”, inclusive fora do sandbox. O cliente declarou o endereço do projeto. O teste obteve apenas a página de erro. A área local de dados não continha os JSON das empresas.

O recorte proposto abrangeu os exercícios encerrados de 2022 a 2024, com ativos totais, lucro líquido e lucro diluído por ação nos 10-K e eventuais 10-K/A apresentados até 31 de dezembro de 2025. Em 2024, a Apple encerrou o exercício em 28 de setembro e a GE em 31 de dezembro. [Apple 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm) · [General Electric 10-K](https://www.sec.gov/Archives/edgar/data/40545/000004054525000015/ge-20241231.htm)

O critério de aceitação exigia cruzar cada fato com a entrega correspondente, conferir todas as combinações de empresa, exercício e indicador e conservar as mudanças de valor observáveis em documentos sucessivos. A atribuição de uma causa contábil a uma mudança exige consultar o filing. [Dicionário da carga](sec.md)
