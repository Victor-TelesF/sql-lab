# Banco Mundial · World Development Indicators

O painel reúne **450 observações anuais** de Argentina (`ARG`), Brasil (`BRA`), Chile (`CHL`), Colômbia (`COL`), México (`MEX`) e Peru (`PER`), de 2000 a 2024. Cada país tem 25 anos completos para as três séries. A API v2 informou que os dados da fonte WDI foram atualizados em 11/11/2026. [World Development Indicators](https://databank.worldbank.org/source/world-development-indicators) · [Documentação da API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation)

## Estrutura

`world_bank.observations` tem uma linha por país, indicador e ano. A combinação dos três é a chave primária. `world_bank.dataset` guarda o identificador do snapshot, o manifesto e o instante de publicação local.

| Campo local | Origem | Tipo e interpretação |
|---|---|---|
| `country_code` | `countryiso3code` | Texto. Código ISO de três letras informado no WDI. |
| `indicator_code` | `indicator.id` | Texto. Identificador da série no WDI. |
| `year` | `date` | Inteiro. Ano de referência da observação, de 2000 a 2024. |
| `value` | `value` | Decimal. Valor positivo com a precisão da resposta original. A unidade depende da série. |

| Série | Unidade e significado | Provedores indicados pelo WDI |
|---|---|---|
| `SP.POP.TOTL` | Pessoas. População residente estimada no meio do ano. | Divisão de População da ONU, órgãos nacionais de estatística, Eurostat e Divisão de Estatística da ONU. [Ficha oficial](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.POP.TOTL) |
| `SP.DYN.LE00.IN` | Anos. Expectativa de vida ao nascer sob as condições de mortalidade do período. | Divisão de População da ONU, órgãos nacionais de estatística e Eurostat. [Ficha oficial](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.DYN.LE00.IN) |
| `NY.GDP.PCAP.KD` | Dólares constantes de 2015 por habitante. PIB ajustado por preços com referência em 2015. | Estatísticas oficiais nacionais, contas nacionais da OCDE e estimativas do Banco Mundial. [Ficha oficial](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/NY.GDP.PCAP.KD) |

As fichas identificam as três séries sob CC BY 4.0. O crédito segue a ordem indicada pela fonte. **The World Bank: World Development Indicators**, com os provedores detalhados em `sourceOrganization` nos JSONs de metadados. O SQL Lab selecionou países, indicadores e anos e organizou os valores como observações anuais. [Licença CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Termos e atribuição](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets)

As comparações descrevem as seis economias selecionadas. As séries demográficas usam estimativas e podem incluir valores interpolados. O PIB constante em dólares segue a metodologia da série e sua unidade difere de uma medida em paridade do poder de compra. Revisões futuras da API podem alterar anos passados. [Metadados de expectativa de vida](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SP.DYN.LE00.IN) · [Metadados de PIB por habitante](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/NY.GDP.PCAP.KD)

## Acesso e reprodução

Abra o terminal PostgreSQL com `python3 lab.py sql`. O snapshot em `data/world_bank/snapshots/` guarda os três JSON de observações, o XML conjunto usado na conferência, quatro JSON de metadados e o manifesto. A validação e a reprodução usam os arquivos locais e o PostgreSQL em execução.

```bash
python3 -m real_data world_bank validate
python3 -m real_data world_bank prepare d256702cdca8596f35caf05dbb1321016e192f23763f2f2b623592400ffab021
```

`python3 -m real_data world_bank acquire` consulta a versão atual do mesmo recorte. Use o identificador acima para reproduzir os dados aceitos. [Aceitação e procedência](world-bank-acceptance.md) · [Desafios](../../challenges/real/README.md#economia-e-demografia--world-development-indicators)
