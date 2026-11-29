# Aceitação do ICOADS no Atlântico Sul

Em 29/11/2026, os dois NetCDF do piloto ficaram disponíveis para estudo offline. O snapshot `508684bc6998ca2ddad89c7d7c47f7077850cbc8a2bba7e13528751eba1d1f91` inclui também duas respostas ASCII do OPeNDAP e seus dois arquivos de atributos. O manifesto registra as seis URLs, parâmetros, tamanhos e hashes SHA-256. [Acesso e dicionário](icoads.md) · [Arquivos e checksums da edição](icoads-avaliacao.md#acesso-e-procedência)

## O que foi conferido

- A conferência independente decodificou os inteiros publicados no OPeNDAP usando o indicador de ausência, a escala e o deslocamento de cada arquivo DAS. Comparou os três eixos e todas as 14.520 posições de cada NetCDF. A tolerância absoluta da temperatura foi 0,0001 °C. As contagens e as máscaras de ausência coincidiram exatamente.
- Das 14.520 posições, 10.771 têm média e contagem e 3.749 têm lacunas nas duas grades. As contagens somam 2.058.903 observações. Apenas 18 das 121 células têm dados em todos os meses. As duas interfaces distribuem o mesmo produto mensal. A verificação alcança a seleção e a leitura dos agregados, sem acesso às medições individuais que originaram as médias.
- A reprodução em diretório descartável gerou o mesmo identificador e manteve o instante de publicação ao repetir a preparação. Uma alteração de 1 °C em uma única posição foi detectada na comparação com OPeNDAP. A preparação e a importação também recusaram o candidato alterado com manifesto recalculado. O ponteiro anterior continuou legível e válido. Alterar uma referência OPeNDAP já publicada na cópia descartável também fez a validação falhar.
- A conferência dos pré-requisitos dos quatro desafios encontrou variação de cobertura, células com séries completas e parciais, pares janeiro–julho comparáveis em cada ano e extremos mensais sensíveis à quantidade de observações. [Enunciados IC01 a IC04](../../challenges/real/README.md#oceanografia--icoads)

A suíte integrada offline passou com os 19 recortes reais e os oito domínios sintéticos, estes no perfil `small` e semente 2026. A execução usou cópias locais e um projeto Compose descartável. Os quatro testes unitários dos geradores também passaram.

Para repetir a aceitação da instalação local em um namespace sem rede externa, execute na raiz do checkout. A opção `--snapshot ID` permite validar uma entrada antes de publicá-la.

```bash
unshare -Urn .venv/bin/python tests/icoads_acceptance.py
```

## Espaço medido

| Componente | Bytes |
|---|---:|
| Dois NetCDF de estudo | 123.112 |
| Quatro referências OPeNDAP | 253.952 |
| Manifesto e ponteiro ativo | 2.598 |
| **Persistência incremental em disco, com diretórios e alocação do sistema de arquivos** | **413.696** |
| Conteúdo temporário da aquisição, medido antes de renomear o diretório para o snapshot definitivo | 379.597 |

A persistência foi medida com `du -sB1 data/icoads`. O piloto pré-existente fica fora do incremento. A publicação reaproveita o diretório temporário e não gera uma segunda cópia preparada das grades. A instalação em arquivos gerou zero bytes de tabelas, índices, WAL e backups. O espaço de trabalho da regressão descartável fica fora da medida.

Após o encerramento da regressão, o banco de estudo, incluindo índices, e os diretórios `data/`, `workspace/`, `investigation/` e `solutions/` somaram 6.516.291.251 bytes. A medida combina `pg_database_size` e os blocos alocados nos diretórios do checkout.
