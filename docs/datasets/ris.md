# Redes · RIPE RIS

O recorte reúne cinco minutos de anúncios e retiradas de rotas BGP recebidos pelo coletor RRC15 no IX.br de São Paulo em 1º de janeiro de 2024. A janela começa às 00h05 UTC e termina às 00h10 UTC, com fim exclusivo. O RIPE NCC distribui as atualizações em arquivos MRT por coletor e intervalo. A aquisição baixou um único arquivo HTTPS público, sem conta ou chave. [Coletores](https://ris.ripe.net/docs/route-collectors/) · [Distribuição MRT](https://ris.ripe.net/docs/mrt/) · [Arquivo original](https://data.ris.ripe.net/rrc15/2024.01/updates.20240101.0005.gz)

**Fonte dos dados: RIPE NCC, Routing Information Service (RIPE RIS).** O RIPE disponibiliza os dados para pesquisa de roteamento. Para os materiais do RIPE NCC, a declaração de copyright prevê uso privado, educacional e de pesquisa com identificação da origem e preservação do original. O MRT fica integralmente no snapshot. A tabela de estudo é uma extração local do SQL Lab. Os arquivos de dados ficam fora do Git. Produtos e serviços comerciais derivados têm condições próprias de autorização e atribuição. [Dados de pesquisa](https://labs.ripe.net/datarepository/data-sets/routing-information-service-ris-raw-dataset/) · [Termos gerais](https://www.ripe.net/about-us/legal/terms-of-service/) · [Copyright](https://www.ripe.net/about-us/legal/copyright-statement/) · [Termos comerciais do RIS](https://www.ripe.net/analyse/internet-measurements/routing-information-service-ris/commercial-use/)

## Unidade e campos

Cada linha de `ris_updates` representa um anúncio ou uma retirada de **um prefixo por um par**. Uma mensagem BGP pode abranger vários prefixos. As ocorrências repetidas são preservadas e os registros de estado da sessão podem ser consultados no MRT original.

| Campo | Tipo | Significado |
|---|---|---|
| `observed_at` | TIMESTAMP | Instante de observação no coletor em UTC, com resolução de um segundo. A ordem entre ocorrências no mesmo segundo fica indeterminada na tabela. |
| `event_type` | VARCHAR | `A` para anúncio e `W` para retirada. |
| `peer_ip` | VARCHAR | Endereço da sessão com o coletor. Identifique o par pelo endereço junto com seu ASN. |
| `peer_asn` | UINTEGER | Número do sistema autônomo do par. Um ASN pode aparecer em mais de uma sessão. |
| `prefix` | VARCHAR | Destino anunciado ou retirado em notação CIDR IPv4 ou IPv6. A família do destino é identificada pelo prefixo. |
| `as_path` | VARCHAR | Caminho de sistemas autônomos comunicado no anúncio. A notação preserva ASNs repetidos e conjuntos entre chaves. Nas retiradas o valor é nulo. |

A janela contém mudanças vistas pelos pares do RRC15. Para reconstruir a tabela de rotas ativa no início seria necessário um estado anterior. Uma retirada pode, portanto, ser a primeira ocorrência observada do par e prefixo. Os dados descrevem roteamento anunciado. Medir o percurso de pacotes ou a disponibilidade de um serviço exigiria outras observações.

## Acesso e reprodução

Na raiz do projeto, em Python ou Jupyter:

```python
from real_data import ris

with ris.connect() as db:
    db.sql("SELECT * FROM ris_updates LIMIT 5").show()
```

Para instalar o recorte em outro ambiente, prepare as dependências conforme a operação do laboratório. O extra `ris` fornece o leitor MRT. A aquisição requer rede. A preparação e a validação usam apenas o snapshot local.

```bash
SNAPSHOT=$(.venv/bin/python -m real_data ris acquire)
.venv/bin/python -m real_data ris prepare "$SNAPSHOT"
.venv/bin/python -m real_data ris validate
```

O MRT e seu manifesto ficam em `data/ris/snapshots/<snapshot>/`. O arquivo consultado pelo DuckDB fica em `data/ris/prepared/<snapshot>/updates.parquet`. O identificador em `data/ris/current` seleciona a versão publicada. [Operação](operations.md) · [Desafios](../../challenges/real/README.md#redes--ripe-ris) · [Aceitação e espaço medido](ris-acceptance.md)
