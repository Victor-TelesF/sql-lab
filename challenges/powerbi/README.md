# Power BI · Painéis sobre o SQL Lab

Quanto os preços subiram em dez anos? Um painel de 41 milhões de corridas responde a um clique em três segundos? Estes 12 desafios usam os dados já carregados no SQL Lab para praticar o Power BI Desktop, da primeira conexão até modelos com várias tabelas, controle de acesso e grandes volumes.

## Como estudar

1. **Conecte** · Siga o [guia de conexão](../../docs/powerbi.md) e confira o ponto de controle do enunciado antes de montar qualquer visual. Se a contagem não bater, o problema está na carga, não no gráfico.
2. **Monte** · Prepare os dados, relacione as tabelas, escreva as medidas e só então desenhe as páginas. Cada enunciado traz a pergunta, as regras de negócio e o que a entrega precisa mostrar. A escolha de como chegar lá é sua.
3. **Confira** · Compare os números do painel com uma consulta SQL sua. Nos desafios de comércio, a conferência pode reaproveitar as soluções de C02 e C05.

Guarde os arquivos `.pbix`, capturas e anotações em `workspace/powerbi/`, fora do Git. Os arquivos `.pbix` guardam uma cópia dos dados importados e podem passar de centenas de megabytes.

## Percurso

Faça os quatro de **Fundamentos** na ordem: cada um parte de uma tabela pequena e acrescenta um passo de preparação. Os de **Investigação** usam várias tabelas relacionadas e comparações no tempo. Os **Avançados** exigem decidir onde agregar, como restringir o acesso e como manter o painel rápido com milhões de linhas.

## Catálogo

| ID | Nível | Fonte | Pergunta |
|---|---|---|---|
| PB01 | Fundamentos | CPI-U | [Quanto os preços subiram em dez anos?](01-fundamentos/pb01.md) |
| PB02 | Fundamentos | World Development Indicators | [O crescimento trouxe mais anos de vida?](01-fundamentos/pb02.md) |
| PB03 | Fundamentos | MRTS | [Dezembro pesa igual em todo o varejo?](01-fundamentos/pb03.md) |
| PB04 | Fundamentos | Recalls da NHTSA | [Quem concentra os recalls de 2024?](01-fundamentos/pb04.md) |
| PB05 | Investigação | Comércio (sintético) | [Como foi o ano comercial de 2024?](02-investigacao/pb05.md) |
| PB06 | Investigação | Comércio (sintético) | [Novembro foi bom ou só foi grande?](02-investigacao/pb06.md) |
| PB07 | Investigação | USGS ComCat | [Onde a Terra tremeu entre 2020 e 2024?](02-investigacao/pb07.md) |
| PB08 | Avançado | Comércio (sintético) | [Cada gerente vê só a sua região?](03-avancado/pb08.md) |
| PB09 | Avançado | GHCN-Daily Brasil | [Onde chove mais no Brasil?](03-avancado/pb09.md) |
| PB10 | Avançado | EIA-930 | [Como a matriz elétrica dos EUA mudou em 2024?](03-avancado/pb10.md) |
| PB11 | Avançado | NYC TLC | [Um painel de 41 milhões de corridas responde rápido?](03-avancado/pb11.md) |
| PB12 | Avançado | NYC TLC | [Para onde vão as corridas de cada distrito?](03-avancado/pb12.md) |

Dicionários: [comércio](../../docs/data-dictionary.md#comércio) · [CPI-U](../../docs/datasets/bls-cpi.md) · [World Bank](../../docs/datasets/world-bank.md) · [MRTS](../../docs/datasets/mrts.md) · [NHTSA](../../docs/datasets/nhtsa.md) · [ComCat](../../docs/datasets/comcat.md) · [GHCN-Daily](../../docs/datasets/ghcn.md) · [EIA-930](../../docs/datasets/eia930.md) · [NYC TLC](../../docs/datasets/tlc.md)
