# Plano de trabalho de AAS — Deteção de phishing em URLs

**Tópico 6 · Projeto 1 · Grupo de dois elementos**  
**Entrega oficial:** 18 de dezembro de 2026, antes do início da aula. A hora exata consta do eLearning.  
**Meta do grupo:** ter o ZIP testado até 16 de dezembro.

## 1. Objetivo e âmbito

Vamos construir uma aplicação de linha de comandos em Python que recebe um URL, analisa o texto do endereço e devolve `PHISHING` ou `LEGITIMO`. A decisão será local. A aplicação não abre o endereço nem consulta serviços de reputação.

A pergunta principal é **com que frequência conseguimos detetar phishing num domínio que o modelo nunca viu?** Como segunda experiência, vamos medir o que acontece quando os endereços têm mais subdomínios do que os usados no treino.

### Modelo de ameaça

Imaginamos um filtro que avisa o utilizador antes de este abrir uma ligação recebida por mensagem. Quem envia uma ligação de phishing pode escolher o texto do caminho e dos parâmetros e, quando controla o domínio, os nomes dos subdomínios. Assumimos que conhece o tipo de filtro, mas desconhece os parâmetros treinados. Neste cenário damos prioridade à deteção de phishing: um falso negativo pode expor credenciais. Também medimos os falsos alarmes porque avisos frequentes em ligações legítimas podem levar o utilizador a ignorá-los. Um URL de aspeto normal num site comprometido é um limite importante desta abordagem.

## 2. Divisão do trabalho

| Responsável | Tarefas | O que entrega ao colega |
|---|---|---|
| Pessoa A — dados e modelos | Confirmar rótulos e origem, preparar os dados, criar as partições, treinar e comparar os modelos. | Script de descarga, contagens por classe, identificação das partições e modelo guardado. |
| Pessoa B — características e aplicação | Implementar a análise lexical, criar a CLI, medir latência e tamanho, gerar a figura da matriz de confusão. | Função de extração partilhada, CLI para um URL ou CSV e medições reproduzíveis. |
| Ambos | Definir a experiência de robustez antes do treino, interpretar erros, escrever o relatório e testar o ZIP. | Resultados verificados e submissão final. |

**Acordo para o primeiro dia.** O dataset limpo terá as colunas `url` e `label`, com `1 = phishing` e `0 = legítimo`. A Pessoa B define a função que transforma cada URL num conjunto ordenado de características. O treino e a aplicação chamam a mesma função. Assim, a Pessoa B pode começar com endereços fictícios enquanto a Pessoa A verifica os dados.

## 3. Fases de desenvolvimento

### Fase 1 — Confirmar os dados e preparar a avaliação

- [ ] Começar pelo dataset de URLs do **recurso 9** do enunciado. Confirmar na documentação se a classe positiva corresponde a phishing. Se a proveniência só permitir afirmar «malicioso», usar o conjunto PhiUSIIL da UCI, que distingue phishing de URLs legítimos. Nesse caso, ler apenas o URL e o rótulo, recodificando o rótulo original da UCI (`0 = phishing`).
- [ ] Criar o script de descarga e registar a fonte e a versão ou data de obtenção. Contar amostras por classe antes e depois da limpeza. Remover entradas vazias, duplicados e endereços com rótulos contraditórios, registando quantos saíram por cada motivo.
- [ ] Extrair o **domínio registável** com uma lista de sufixos públicos disponível localmente. Por exemplo, `loja.exemplo.pt` e `conta.exemplo.pt` pertencem ao mesmo grupo. Para um endereço IP, usar o próprio IP como grupo.
- [ ] Reservar primeiro os grupos da experiência de robustez descrita na fase 4. Dividir os restantes domínios em treino, validação e teste principal, apontando para 70/15/15. Se houver datas fiáveis, respeitar a ordem temporal e documentar o tratamento dos grupos que atravessam os cortes.
- [ ] Fixar a semente e guardar a atribuição de cada grupo. Confirmar por código que há **zero domínios partilhados** entre partições e registar a contagem de ambas as classes em cada uma.

### Fase 2 — Extrair características e criar a CLI

Vamos começar com características fáceis de calcular e explicar: comprimentos do URL, do nome do servidor, do caminho e da query; número de subdomínios; contagens de dígitos, hífenes, pontos e sinais `@`; proporção de dígitos; e um indicador de endereço IP. Usaremos o URL completo, preservando o caminho e os parâmetros.

A aplicação deve aceitar um endereço ou um CSV com a coluna `url`. No modo CSV, devolve uma classificação por linha e identifica entradas inválidas sem interromper o lote. Estes são os comandos que planeamos disponibilizar:

```bash
python -m src.app --url "https://loja.example/encomendas/42"
python -m src.app --file exemplos.csv
```

### Fase 3 — Treinar e escolher o modelo

| Método | Papel na experiência |
|---|---|
| Classe maioritária do treino | Referência trivial para interpretar os resultados. |
| Regressão logística | Modelo linear, compacto e rápido. O escalonamento das características é ajustado apenas no treino. |
| Árvore de decisão de profundidade limitada | Alternativa simples que consegue combinar condições, por exemplo comprimento e número de subdomínios. |

Treinamos os dois modelos com as mesmas características e partições. Escolhemos o modelo pelo **F1 da classe phishing na validação**, registando também a precisão e o recall. Em caso de empate, preferimos o que tiver menos falsos negativos. Fixamos o modelo e o limiar antes de avaliar os testes. Guardamos o pré-processamento necessário juntamente com o modelo.

### Fase 4 — Avaliar o resultado e a mudança de distribuição

**Teste principal.** Comparar os três métodos numa tabela com precisão, recall e F1 para phishing. Se as classes estiverem desequilibradas, acrescentar a área sob a curva precisão–recall (PR-AUC), indicando como foi calculada. Apresentar a matriz de confusão do modelo escolhido e explicar pelo menos um falso positivo e um falso negativo observados, se existirem.

**Teste de robustez.** A pergunta é se o filtro mantém o desempenho em URLs com **dois ou mais subdomínios**. Antes do treino, identificar os domínios que contêm esses URLs e reservá-los por inteiro. No teste de robustez, pontuar apenas os URLs desses grupos que satisfazem a condição. Com o mesmo modelo e limiar, comparar o **recall de phishing** e a **taxa de falsos positivos entre URLs legítimos** com o teste principal. Apresentar as contagens junto às percentagens. Se a inspeção inicial revelar poucos casos de uma classe ou deixar o treino demasiado pequeno, definir e documentar outro corte antes de treinar. Uma diferença de desempenho descreve estes conjuntos de URLs; por si só, não demonstra que o número de subdomínios causou a diferença.

**Custo.** Medir o tamanho do modelo guardado e o tempo médio em milissegundos por URL, desde a extração das características até à previsão. Carregar o modelo uma vez, repetir a medição sobre o mesmo lote e registar a máquina e o número de URLs utilizados.

### Fase 5 — Relatório, reprodução e entrega

O `README.md` é o relatório. Seguimos o modelo da cadeira: identificação dos autores, resumo, problema e modelo de ameaça, trabalho relacionado, dados e método, resultados, experiência de robustez, limitações, instalação, execução e referências. Identificamos que partes tiveram apoio de IA.

O ZIP contém o código, o ficheiro de dependências, o dataset ou o script para o descarregar, o README e as figuras nele referidas. Usamos os números de estudante como nome da equipa. O teste final é feito pelo colega que não preparou o pacote: extrair o ZIP numa pasta limpa, seguir o README, reproduzir a tabela principal e executar os dois modos da CLI.

## 4. Estrutura prevista

```text
scripts/download_data.py   # Obter os dados a partir da fonte documentada
src/features.py            # Extrair características e identificar o domínio registável
src/train.py               # Limpar, dividir, treinar e guardar o modelo
src/evaluate.py            # Reproduzir métricas, figuras e medições de custo
src/app.py                 # Classificar um URL ou um CSV
data/                      # Dados obtidos ou preparados pelos scripts
models/                    # Modelo guardado
results/                   # Tabelas e figuras usadas no relatório
requirements.txt
README.md
```

## 5. Calendário proposto

| Até | Resultado que devemos conseguir verificar |
|---|---|
| **30 nov.** | Escolher a fonte, confirmar os rótulos e combinar o formato dos dados e das características. |
| **4 dez.** | Ter partições sem domínios em comum e uma primeira CLI que consegue ler os dois tipos de entrada. |
| **8 dez.** | Ter os três métodos comparados em validação e a CLI ligada ao modelo escolhido. |
| **12 dez.** | Fechar os dois testes, a análise de erros e as medições de latência e tamanho. |
| **16 dez.** | Concluir o README e reproduzir os resultados a partir do ZIP numa pasta limpa. |
| **18 dez., antes da aula** | Submeter a versão verificada no eLearning. |

## 6. Referências de trabalho

- [Enunciado oficial do Projeto 1 e critérios de avaliação](https://github.com/detiuaveiro/aas/blob/main/projects/project01.md)
- [Slides do Projeto 1 — tópico 6](https://github.com/detiuaveiro/aas/blob/main/slides/slides_project01.pdf)
- [Modelo oficial do README](https://github.com/detiuaveiro/aas/blob/main/projects/templates/README.md)
- [Dataset indicado no recurso 9](https://www.kaggle.com/datasets/siddharthkumar25/malicious-and-benign-urls)
- [Dataset alternativo com rótulos explícitos de phishing — PhiUSIIL, UCI](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset)
