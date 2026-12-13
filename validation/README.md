# Validação independente

As verificações são escritas diretamente em SQL, sem chamar o gerador Python. Execute `python3 lab.py validate` para verificar a integridade após uma carga ou experimento. Passe `--domain` com `commerce`, `telemetry`, `finance`, `weather`, `ocean`, `logistics`, `infra` ou `benchmark` para selecionar um domínio. A validação conjunta exige os oito manifestos.

Na telemetria v3, o SQL compara cada recepção com a grade do perfil e as exceções de transporte previstas. Também confere a janela do lote, os conflitos de recepção e a cobertura dos lotes reprocessados. As cargas de telemetria v2 seguem os critérios da versão original.

Em finanças, o SQL confere a cobertura econômica mensal, os regimes, o encadeamento do índice e a composição das carteiras. Para cada contrato, reconstitui as datas, o saldo de abertura de cada período e as parcelas de principal e juros. A comparação do registro é exata ao centavo. [Dicionário de finanças](../docs/data-dictionary.md#finanças-e-economia)

Em meteorologia, o SQL verifica localização, cobertura da grade, flags de qualidade, fases e amplitudes de temperatura, dependência entre as variáveis e contraste regional durante o episódio de calor. [Dicionário de meteorologia](../docs/data-dictionary.md#meteorologia)

Em oceanografia, o SQL confere a grade de cada série, os ciclos completos, a propagação da maré entre pontos, a fase em profundidade, a convenção vetorial e a continuidade ao cruzar o norte. [Dicionário de oceanografia](../docs/data-dictionary.md#oceanografia)

Em logística, o SQL confere continuidade das rotas, cronologia, conservação dos paletes, capacidade por partida e formação de filas nos dias de pico. O verificador de propostas também avalia despachos alternativos. [Aceitação de logística](../docs/maintenance.md#aceitação-dos-desafios-de-logística)

Em infraestrutura, o SQL confere reservas, grade das sondas, cobertura das métricas, consumo e latência durante cada incidente e nas janelas adjacentes. [Aceitação de infraestrutura](../docs/maintenance.md#aceitação-dos-desafios-de-infraestrutura)

Em benchmark, o SQL confere a grade por minuto, a concentração nas contas mais ativas, a cobertura das contas raras em cada intervalo de dez minutos e a população de falhas. O protocolo também verifica igualdade entre os resultados das duas configurações medidas. [Protocolo de benchmark](../docs/benchmark.md)

Na trilha de Power BI, `powerbi.sql` recalcula os pontos de controle dos enunciados PB01 a PB12 em consultas somente leitura. [Guia de conexão](../docs/powerbi.md)

Registre hipóteses, unidades, conferências e limitações em [investigation/](../investigation/). Resultados numéricos não são exibidos automaticamente. Guarde suas resoluções em [solutions/](../solutions/).
