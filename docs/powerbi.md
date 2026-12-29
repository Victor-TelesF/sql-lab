# Power BI sobre o SQL Lab

Este guia liga o Power BI Desktop, no Windows, ao PostgreSQL de estudo que roda no WSL2, e indica as tabelas de cada desafio da [trilha de Power BI](../challenges/powerbi/README.md). Ele não traz soluções.

## Conexão

O Compose publica o PostgreSQL em `127.0.0.1:5502` dentro do WSL2, e o Windows alcança essa porta por `localhost`. Em 13/12/2026 o teste abaixo, executado no PowerShell do Windows, retornou `True` com o projeto `sql-lab-study` no ar.

```powershell
(Test-NetConnection -ComputerName localhost -Port 5502).TcpTestSucceeded
```

Se retornar `False`, suba o laboratório no WSL com `docker compose up -d` na raiz do repositório e repita o teste. [Operação do ambiente](datasets/operations.md)

No Power BI Desktop:

1. **Obter dados › Banco de dados PostgreSQL.**
2. Servidor `localhost:5502`, banco `sql_lab`.
3. Na autenticação, escolha **Banco de dados** e informe `POSTGRES_USER` e `POSTGRES_PASSWORD` do arquivo `.env` local.
4. O servidor de estudo não usa SSL. Quando o Power BI avisar que não conseguiu uma conexão criptografada, aceite a conexão sem criptografia. Ela fica restrita à máquina local.
5. No navegador, os schemas aparecem como prefixo das tabelas, por exemplo `commerce.orders`.

O Power BI só lê os dados. Mesmo assim, não use o `.pbix` para escrever consultas que alterem o banco.

A janela de conexão oferece os modos **Importar** e **DirectQuery**. No Importar, o Power BI guarda uma cópia comprimida dos dados no arquivo; no DirectQuery, cada visual consulta o banco. Os desafios avançados pedem que você compare os caminhos e registre o resultado.

### Mapas

Os visuais de mapa vêm desativados em algumas instalações. Ative-os em **Arquivo › Opções e configurações › Opções › Segurança**, no bloco de visuais de mapa. PB07 e PB09 usam latitude e longitude numéricas.

### Arquivos Parquet e DuckDB

As corridas do NYC TLC também estão em Parquet, um arquivo por mês, e numa cópia DuckDB. O Windows lê os Parquet pelo caminho de rede do WSL, com o conector **Parquet** ou **Pasta**:

```text
\\wsl.localhost\<distribuição>\<caminho do clone>\data\tlc\snapshots\<snapshot>\
```

Troque `<distribuição>` pelo nome da distribuição WSL (por exemplo `Ubuntu`) e `<caminho do clone>` pela pasta do repositório. O identificador do snapshot está em `data/tlc/current`. O Power BI não tem conector nativo para DuckDB; para usá-lo é preciso instalar o driver ODBC do DuckDB no Windows.

## Tabelas por desafio

| Desafio | Origem no PostgreSQL | Linhas |
|---|---|---|
| PB01 | `bls_cpi.observations` | 120 |
| PB02 | `world_bank.observations` | 450 |
| PB03 | `mrts_full.sales`, `mrts_full.categories` | 1.344 nas oito séries de 2018 a 2024 |
| PB04 | `nhtsa.campaigns` | 1.073 recebidas em 2024 |
| PB05, PB06, PB08 | `commerce.customers`, `products`, `orders`, `order_items`, `refunds` | 12.000 clientes, 300.000 pedidos, 750.265 linhas, 35.541 estornos |
| PB07 | `comcat_full.events` | 37.273 no período e na magnitude do enunciado |
| PB09 | `ghcn_br.stations`, `ghcn_br.observations` | 3.219 estações, 8.735.509 observações |
| PB10 | `eia930.generation`, `eia930.balance`, `eia930.authorities` | 6.709.603 geração, 535.824 horas de balanço, 69 autoridades |
| PB11, PB12 | `tlc.yellow_trips`, `tlc.taxi_zones` | 41.169.720 corridas, 265 zonas |

As contagens das tabelas grandes vêm das cargas registradas nos dicionários. As regras de negócio e o significado das colunas estão nos dicionários de cada fonte, linkados no [catálogo da trilha](../challenges/powerbi/README.md).

## Onde guardar

Salve `.pbix`, capturas e registros de desempenho em `workspace/powerbi/`. A pasta fica fora do Git; um `.pbix` importado com milhões de linhas pode ter centenas de megabytes.

## Conferência

A [conferência da trilha](../validation/powerbi.sql) recalcula em SQL os pontos de controle dos enunciados. Rode-a para comparar com o que o Power BI carregou:

```bash
docker compose exec -T postgres psql -U lab -d sql_lab -f - < validation/powerbi.sql
```
