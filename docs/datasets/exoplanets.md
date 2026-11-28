# NASA Exoplanet Archive · Planetas confirmados

O recorte reúne **4.061 planetas confirmados de 3.403 hospedeiros**, com ano de descoberta entre 2015 e 2024, inclusive. A origem é a tabela Planetary Systems Composite Parameters do NASA Exoplanet Archive, operado pelo Caltech/IPAC para o programa de exploração de exoplanetas da NASA. O arquivo tem acesso público e orienta o uso em pesquisa com o devido crédito ao arquivo e às referências utilizadas. A licença de redistribuição do conjunto compilado ficou sem confirmação nas páginas consultadas. Os CSVs permanecem na instalação local. [Acesso TAP](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html) · [FAQ](https://exoplanetarchive.ipac.caltech.edu/docs/faq.html) · [Créditos e citações](https://exoplanetarchive.ipac.caltech.edu/docs/acknowledge.html) · [Christiansen et al. (2025)](https://doi.org/10.3847/PSJ/ade3c2)

## Estrutura

`exoplanets.hosts` guarda uma linha por nome de hospedeiro e `exoplanets.planets` guarda uma linha por nome de planeta, com vínculo obrigatório ao hospedeiro. A carga rejeita distâncias, referências de distância ou totais conflitantes para o mesmo hospedeiro. `exoplanets.dataset` registra o identificador do snapshot, o manifesto e o instante da publicação local. Os campos numéricos preservam a precisão decimal do CSV e células vazias ficam nulas. [Definições oficiais](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html)

```mermaid
erDiagram
    HOSTS ||--|{ PLANETS : "abriga no recorte"
```

| Campo local | Origem | Tipo e interpretação |
|---|---|---|
| **Em `hosts`** | | |
| `host_name` | `hostname` | Texto. Nome catalogado do hospedeiro e chave do cadastro. |
| `catalog_planet_count` | `sy_pnum` | Inteiro. Número de planetas no sistema segundo o catálogo, abrangendo anos fora do recorte. |
| `distance_pc` | `sy_dist` | Decimal. Distância ao sistema, em parsecs. |
| `distance_reference` | `sy_dist_reflink` | Texto. Referência da distância com a marcação original. |
| **Em `planets`** | | |
| `planet_name` | `pl_name` | Texto. Nome catalogado do planeta e chave da carga. |
| `host_name` | `hostname` | Texto. Referência ao hospedeiro. |
| `discovery_year` | `disc_year` | Inteiro. Ano de descoberta atribuído pelo arquivo. |
| `discovery_method` | `discoverymethod` | Texto. Método atribuído à descoberta. |
| `discovery_facility` | `disc_facility` | Texto. Instalação ou missão associada à descoberta. |
| `orbital_period_days` | `pl_orbper` | Decimal. Período orbital, em dias. |
| `radius_earth` | `pl_rade` | Decimal. Raio em unidades do raio da Terra. |
| `orbital_period_reference`, `radius_reference` | `pl_orbper_reflink`, `pl_rade_reflink` | Texto. Referências originais do TAP com a marcação HTML fornecida pela fonte. |

O catálogo combina parâmetros de publicações distintas e pode calcular raios quando faltam medições publicadas. A mesma linha pode reunir estimativas de procedências diferentes. Neste snapshot faltam 24 distâncias, 237 períodos orbitais e 20 raios. O ano de descoberta delimita o recorte. Os valores são os disponíveis no arquivo na data da extração e podem incluir revisões posteriores ao ano da descoberta. Diferenças de cobertura e de seleção observacional limitam comparações entre métodos. [Como o catálogo compõe os parâmetros](https://exoplanetarchive.ipac.caltech.edu/docs/pscp_about.html)

## Acesso e reprodução

Abra o PostgreSQL com `python3 lab.py sql`. A validação e a reprodução usam os CSVs e o manifesto em `data/exoplanets/snapshots/` e funcionam offline com o banco local em execução.

```bash
python3 -m real_data exoplanets validate
python3 -m real_data exoplanets prepare 08d1d4407b6c3cc4d78bd2c177666deedd2ef0e0304b96201ec7a442ac8a125b
```

`python3 -m real_data exoplanets acquire --first-year 2015 --last-year 2024` consulta o catálogo atual. Use `prepare` com o mesmo snapshot local para atualizar a estrutura anterior e preservar o instante da publicação. [Aceitação, procedência e espaço](exoplanets-acceptance.md) · [Desafios](../../challenges/real/README.md#astronomia--nasa-exoplanet-archive)
