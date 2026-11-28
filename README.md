# SQL Lab

Laboratório privado de investigação com SQL, bancos de dados e computação científica. O PostgreSQL reúne oito domínios sintéticos, um catálogo sísmico, metadados oceanográficos e séries de operação da rede elétrica. DuckDB e arquivos científicos locais ampliam as opções de prática.

[Ponto de retomada e próximos lotes](docs/proximas-etapas.md)

## Começar

Requisitos: Docker com Compose v2 ou superior e Python 3.10+ (sem bibliotecas adicionais). Execute na raiz do repositório, no terminal do WSL/Linux/macOS; no Windows, use `python` no lugar de `python3`.

```bash
python3 lab.py up
python3 lab.py sql
```

O primeiro comando sobe o PostgreSQL, aplica migrations, popula o conjunto `small` e valida o ambiente. O segundo abre o terminal SQL. Para conectar uma extensão do VS Code: servidor `localhost`, porta `5502`, banco `sql_lab`, usuário `lab`, senha `sql_lab_local_only`. Essas credenciais são exclusivas do laboratório local. Opcionalmente copie `.env.example` para `.env` antes da primeira execução para alterá-las.

Escolha uma pergunta em [desafios](challenges/README.md). O [dicionário](docs/data-dictionary.md) explica os domínios sintéticos. Consulte o [catálogo de fontes reais](docs/datasets/README.md) para descobrir os recortes e abrir seus dicionários.

Salve consultas exploratórias, notebooks e anotações em [investigation/](investigation/). Guarde suas resoluções em [solutions/](solutions/). Versione essas pastas para retomar os estudos em outro ambiente. Use `workspace/` para arquivos temporários e relatórios locais. Para executar um arquivo SQL, passe o caminho ao comando `run`.

```bash
python3 lab.py run solutions/ocean/01.sql
```

### Dados reais

ComCat, o catálogo Argo, os balanços e intercâmbios da EIA-930, os fatos financeiros da [SEC](docs/datasets/sec.md), as séries meteorológicas do [GHCN-Daily](docs/datasets/ghcn.md) e as estimativas históricas do PIB real do [BEA](docs/datasets/bea.md) estão disponíveis no terminal PostgreSQL. Use o mesmo terminal para explorar planetas confirmados, indicadores de seis países latino-americanos e vendas mensais do varejo dos Estados Unidos. [NASA Exoplanet Archive](docs/datasets/exoplanets.md) · [Banco Mundial](docs/datasets/world-bank.md) · [MRTS](docs/datasets/mrts.md)

Para explorar os Parquet do NYC TLC, do Gaia DR3, do RIPE RIS, dos [voos do BTS](docs/datasets/bts.md), dos [pagamentos do CMS](docs/datasets/cms.md), dos [fluxos de carga do FAF6](docs/datasets/faf.md) e dos [mercados elétricos do OPSD](docs/datasets/opsd.md), os perfis NetCDF do Argo ou o catálogo e os espectros do SDSS DR19, inicie o ambiente científico já preparado.

```bash
.venv/bin/jupyter lab
```

Os [desafios com dados reais](challenges/real/README.md) apontam para os dicionários e comandos de acesso. A [operação das fontes reais](docs/datasets/operations.md) registra os comandos de manutenção, a aceitação offline e o armazenamento medido.

## Uso cotidiano

```bash
python3 lab.py status
python3 lab.py validate
python3 lab.py down
```

`down` mantém os dados. `up` com a mesma escala e semente mantém os dados existentes; para um conjunto diferente, a ferramenta exige uma substituição explícita. A validação verifica a integridade dos dados de estudo.

Para estudar um único domínio, passe `--domain` com `commerce`, `telemetry`, `finance`, `weather`, `ocean`, `logistics`, `infra` ou `benchmark` em `up`, `migrate`, `seed`, `validate` e `status`. Sem o seletor, os comandos abrangem os oito domínios. Cada um pode usar sua própria escala e semente. Use a validação por domínio se instalou apenas parte do catálogo.

```bash
python3 lab.py up --domain commerce
python3 lab.py status --domain commerce
python3 lab.py up --domain finance --scale medium
python3 lab.py validate --domain finance
```

| Escala | Clientes | Pedidos | Posições de telemetria antes das falhas | Carteiras | Contratos financeiros | Estações meteorológicas | Transectos oceânicos | Redes logísticas | Hosts de infraestrutura | Eventos de benchmark |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| small | 300 | 1.200 | 9.600 | 12 | 240 | 4 | 1 | 1 | 2 | 20.000 |
| medium | 3.000 | 30.000 | 120.000 | 100 | 4.000 | 16 | 6 | 16 | 16 | 500.000 |
| large | 12.000 | 300.000 | 1.200.000 | 1.000 | 40.000 | 96 | 40 | 128 | 128 | 4.000.000 |

`small` é o perfil cotidiano. Escolha `medium` ou `large` por domínio quando a investigação exigir mais dados ou uma carga de desempenho. As dimensões consideram a cobertura dos desafios. A referência de armazenamento é de aproximadamente 60 GB para os dados persistentes do laboratório, incluindo dados reais e índices. [Medição dos perfis](docs/verification.md#lote-10--aceitação-do-conjunto-completo)

```bash
python3 lab.py seed --domain commerce --scale medium --seed 2027 --replace
python3 lab.py validate --domain commerce
```

`--replace` apaga e repopula as tabelas dos domínios selecionados. A transação preserva índices de estudo e desfaz toda a substituição se uma carga falhar. Referências externas podem impedir a substituição. Para retomar o comércio do exemplo, use `up --domain commerce --scale medium --seed 2027`.

O catálogo de comércio v3 tem 23 desafios. Uma base de comércio anterior continua disponível para consulta e validação. Para adotar a v3, escolha a escala e a semente desejadas e substitua explicitamente apenas `commerce`, como no exemplo acima.

Telemetria v3 tem 19 desafios e inclui lotes de ingestão e reprocessamento. Para adotar a v3 sobre uma carga anterior, use `python3 lab.py seed --domain telemetry --replace` com a escala e a semente escolhidas. A migration preserva a versão anterior até essa substituição explícita. [Operação de telemetria](docs/maintenance.md#aceitação-dos-desafios-de-telemetria-v3)

Finanças e economia tem 23 desafios sobre fluxo de caixa, juros, desconto e inflação. `python3 lab.py up --domain finance` instala o domínio ao lado de uma base existente. Para escolher a escala e a semente de finanças, passe `--scale` e `--seed` no mesmo comando. [Dados de finanças](docs/data-dictionary.md#finanças-e-economia) · [Extensão e operação](docs/maintenance.md)

Meteorologia tem 18 desafios sobre temperatura, umidade, chuva e qualidade das medições. Os perfis cobrem três anos completos com observações a cada duas horas nos horários previstos. Use `python3 lab.py up --domain weather` para instalar o domínio. [Dados de meteorologia](docs/data-dictionary.md#meteorologia) · [Desafios de meteorologia](challenges/README.md#meteorologia)

Oceanografia tem 17 desafios sobre nível da maré, propagação entre pontos e correntes em duas profundidades. Use `python3 lab.py up --domain ocean` para instalar a campanha sintética de quatro dias. [Dados de oceanografia](docs/data-dictionary.md#oceanografia) · [Desafios de oceanografia](challenges/README.md#oceanografia)

Logística e operações tem 18 desafios sobre rotas, filas, prazos e capacidade de transporte. Use `python3 lab.py up --domain logistics` para instalar as quatro semanas de expedições. [Dados de logística](docs/data-dictionary.md#logística-e-operações) · [Desafios de logística](challenges/README.md#logística-e-operações)

Infraestrutura computacional tem 17 desafios sobre reservas, demanda, latência e disponibilidade. Use `python3 lab.py up --domain infra` para instalar a semana de operação. [Dados de infraestrutura](docs/data-dictionary.md#infraestrutura-computacional) · [Desafios de infraestrutura](challenges/README.md#infraestrutura-computacional)

Benchmark e otimização tem 15 desafios sobre seletividade, planos de execução e custo de índices. Instale com `python3 lab.py up --domain benchmark`. [Dados de benchmark](docs/data-dictionary.md#benchmark-e-otimização) · [Desafios de benchmark](challenges/README.md#benchmark-e-otimização) · [Protocolo de medição](docs/benchmark.md)
