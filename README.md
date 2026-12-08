# Deteção de phishing em URLs

| Autor | Número de estudante | E-mail institucional |
|---|---:|---|
| Ricardo Duarte | 138628 | ricardorduarte@ua.pt |
| Fábio Oliveira | 138627 | oliveira.fabio@ua.pt |

Aprendizagem Aplicada à Segurança · Universidade de Aveiro · Projeto 1, tópico 6 · Equipa 138628–138627

## Resumo

Um aviso de phishing tem de chegar antes de a pessoa abrir a ligação. Este projeto avalia quanto se consegue inferir usando apenas os caracteres de um URL. A aplicação recebe um endereço HTTP/HTTPS ou um CSV e classifica cada entrada localmente. A partir do PhiUSIIL preparámos 235 370 URLs únicos e extraímos onze características lexicais. Comparámos a previsão da classe maioritária, a regressão logística e uma árvore de decisão, mantendo cada domínio registável numa única partição. No teste principal, a regressão logística detetou 7 144 dos 7 479 URLs de phishing, com 153 falsos alarmes em 19 642 ligações legítimas. O F1 foi 0,967. Num teste independente com pelo menos dois subdomínios, o mesmo modelo detetou apenas 1 424 dos 20 684 casos de phishing. Encontrámos ainda uma limitação na recolha: todos os exemplos legítimos têm HTTPS e apontam para a raiz do site. Os resultados mostram que mesmo um bom teste por domínios inéditos pode sobrestimar a cobertura do filtro perante outras estruturas de URL.

## Problema e modelo de ameaça

O cenário é um aviso local antes de abrir uma ligação recebida por mensagem. Quem prepara uma página de phishing pode escolher o caminho e os parâmetros e, se controlar o domínio, os subdomínios. Admitimos que conhece o tipo de filtro. Um falso negativo deixa passar uma ligação que pode recolher credenciais. Um falso positivo interrompe a navegação legítima e, quando frequente, reduz a confiança nos avisos. A aplicação observa o endereço recebido, incluindo o caminho e a query. O conteúdo da página, o destino de um redirecionamento e o estado atual do site ficam fora do seu alcance.

## Trabalho relacionado

Prasad e Chandra disponibilizaram o PhiUSIIL com informação lexical e atributos extraídos das páginas. Neste trabalho conservamos apenas o URL bruto e a classe e calculamos os atributos localmente. Do laboratório de spam da cadeira adotamos a comparação de classificadores simples no mesmo teste. Aqui a unidade de separação é o domínio registável, porque vários endereços podem pertencer ao mesmo site. [Artigo PhiUSIIL](https://doi.org/10.1016/j.cose.2023.103545) · [Laboratório de spam da AAS](https://github.com/detiuaveiro/aas/blob/main/practice/spam/guide_02_01.md)

## Dados e método

O script verifica o SHA-256 do ficheiro original da versão 2. Recodifica phishing como 1 (originalmente 0) e legítimo como 0 (originalmente 1) para facilidade nossa. Conserva URLs HTTP(S) com servidor identificado, remove espaços nos extremos e elimina repetições do mesmo texto. As 235 795 linhas iniciais continham 425 ocorrências repetidas, zero rótulos contraditórios e zero entradas rejeitadas pelo filtro de formato. Restaram 134 850 URLs legítimos e 100 520 de phishing. O conjunto utilizado não fornece datas individuais de recolha para uma divisão cronológica. [Dados dos autores, versão 2 · CC BY 4.0](https://data.mendeley.com/datasets/shwpxscxy2/2) · [Definição dos rótulos](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset)

### Partições e prevenção de fuga de informação

Identificámos o domínio registável com a lista pública de sufixos incluída no `tldextract`, em modo offline, usando sufixos públicos da secção ICANN. Endereços IP são agrupados pelo próprio IP. Para um sufixo desconhecido, usamos as duas últimas componentes do servidor como aproximação. Reservámos todos os domínios que continham pelo menos um URL com dois ou mais subdomínios. Dentro destes grupos, só os endereços que satisfazem essa condição entram no teste de robustez. Os restantes ficam excluídos. Por exemplo, reservar um domínio devido a `a.b.exemplo.pt` também impede que `www.exemplo.pt` entre no treino.

Para cada domínio restante, calculámos SHA-256 de `42:domínio` e usamos os primeiros oito bytes, módulo 100, para o atribuir a treino (0–69), validação (70–84) ou teste (85–99). O programa verifica que as quatro partições avaliadas partilham zero domínios. A divisão controla o domínio registável. Uma campanha pode abranger vários domínios e o conjunto não fornece identificadores de campanha.

| Partição | Legítimos | Phishing | Domínios |
|---|---:|---:|---:|
| Treino | 91 323 | 37 495 | 119 156 |
| Validação | 19 589 | 7 727 | 25 593 |
| Teste principal | 19 642 | 7 479 | 25 599 |
| Robustez, dois ou mais subdomínios | 3 884 | 20 684 | 5 161 |
| Excluídos dentro de domínios reservados | 412 | 27 135 | 1 476 |

### Características, modelos e seleção

As onze características são os comprimentos dos URLs, servidores, caminhos e queries, o número de subdomínios, a contagem e a proporção de dígitos, as contagens de hífenes, pontos e sinais `@` e um indicador de IP. Os comprimentos contam caracteres. A proporção de dígitos e as contagens de símbolos usam o endereço completo. A CLI e o treino importam a mesma função de extração.

1. **Maioria.** Prevê sempre a classe mais frequente do treino, legítimo.
2. **Regressão logística.** Padroniza os atributos a partir do treino e combina os seus valores num score. Usámos regularização L2 com o valor predefinido de `C=1`.
3. **Árvore.** Profundidade máxima 5 e pelo menos 20 exemplos por folha. Permite modelar combinações de condições com tamanho limitado.

Para cada modelo aprendido, escolhemos em validação o limiar que maximiza o F1 de phishing. Em empate preferimos maior recall. O F1 de validação foi 0,966 para a logística (limiar 0,375718) e 0,705 para a árvore (0,362587). A CLI usa a logística e o limiar guardado com o modelo. Durante o desenvolvimento houve uma execução exploratória com limiar 0,5. O procedimento de seleção final usa exclusivamente os rótulos de validação, mantendo os pesos ajustados no treino.

## Resultados

### Teste principal

A regressão logística detetou 7 144 dos 7 479 URLs de phishing no teste por domínios. A árvore de decisão detetou 4 077. A regressão também gerou menos falsos alarmes entre os 19 642 URLs legítimos do teste (153 contra 352). Já tínhamos escolhido a regressão em validação e foi esse o modelo que usámos na aplicação.

| Modelo | Precisão | Recall | F1 | AP |
|---|---:|---:|---:|---:|
| Classe maioritária | 0,000 | 0,000 | 0,000 | 0,276 |
| Regressão logística | 0,979 | 0,955 | 0,967 | 0,982 |
| Árvore de decisão | 0,921 | 0,545 | 0,685 | 0,705 |

Os valores referem-se à classe phishing. A precisão média (AP) resume o desempenho ao longo de vários limiares. Como a referência classificou todos os URLs como legítimos, registámos a sua precisão como zero. [Tabela gerada pelo script](results/teste.csv)

![Matriz de confusão da regressão logística no teste principal](results/matriz.png)

### Dois exemplos de erro

O registo 775 era um URL legítimo em HTTPS, com três dígitos e caminho vazio. O modelo marcou-o como phishing. O registo 1498 também usava HTTPS e tinha caminho vazio, mas era phishing e passou sem aviso. Os dois tinham um subdomínio. A numeração refere-se aos registos de `data/urls.csv`, a contar a partir de 1 e sem o cabeçalho. [Características destes dois registos](results/metrics.json)

### Tempo de execução

Com o modelo já carregado, classificar um endereço demorou em média 0,115 ms. Medimos desde a extração das características até à previsão, em três passagens pelos mesmos 1 000 URLs do teste, classificados um de cada vez.

A execução completa de `python -m src.train` demorou cerca de 4,9 s. Esta medição começa na leitura do CSV preparado e inclui a criação das partições, o treino, a avaliação, a figura e o teste de latência. As medições foram feitas em Windows, com Python 3.12.14 e um AMD Ryzen 7 8845HS.

## Robustez e viés de recolha

### URLs com dois ou mais subdomínios

Reservámos todos os domínios que tinham pelo menos um endereço com dois ou mais subdomínios. No teste de robustez avaliámos apenas os URLs desses domínios que cumpriam a condição. Usámos o mesmo modelo e o mesmo limiar do teste principal.

O recall passou de 95,52% para 6,88%. Houve 0 falsos alarmes, e 19 260 de 20 684 URLs de phishing passaram sem aviso. Este grupo tem outros domínios e uma proporção diferente de phishing, pelo que a diferença não pode ser atribuída apenas ao número de subdomínios.

| Grupo | Legítimos | Phishing | Phishing detetado | Recall | Falsos alarmes |
|---|---:|---:|---:|---:|---:|
| Teste principal | 19 642 | 7 479 | 7 144 | 95,52% | 153 (0,78%) |
| Dois ou mais subdomínios | 3 884 | 20 684 | 1 424 | 6,88% | 0 (0,00%) |
| HTTPS e caminho vazio ou `/` (parte do teste principal) | 19 642 | 605 | 431 | 71,24% | 153 (0,78%) |

### URLs com estrutura semelhante à dos legítimos

No PhiUSIIL preparado, os 134 850 URLs legítimos usam HTTPS, têm caminho vazio ou `/` e não têm parâmetros. Isto deixa de fora páginas legítimas com caminhos internos, como uma notícia ou uma página de produto.

Para perceber quanto é que a composição do conjunto afeta a leitura dos resultados, voltámos ao teste principal e mantivemos os URLs HTTPS com caminho vazio ou `/`. O modelo detetou 431 dos 605 endereços de phishing nesse subconjunto (71,24%). Os 19 642 URLs legítimos do teste principal cumprem todos essa condição, por isso os 153 falsos alarmes repetem-se.

## Conclusão

O detetor é pequeno e rápido e separa bem as classes no teste principal. O resultado mais importante para a sua utilização é a perda de cobertura no grupo reservado. O próximo estudo deverá incluir páginas legítimas com caminhos internos e exemplos de phishing de outra fonte, idealmente com datas. Isso permitiria testar falsos alarmes em navegação normal e generalização temporal antes de considerar o filtro para avisos reais.

## Instalar e executar

Na raiz do projeto, com Python 3.12 e PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.app --url "https://www.example.org"
```

Para o modo em lote, criar um CSV UTF-8 com uma coluna `url` e executar:

```powershell
"url","https://www.example.org","endereco-invalido" | Set-Content -Encoding utf8 exemplos.csv
.\.venv\Scripts\python.exe -m src.app --file exemplos.csv
```

O terminal apresenta `url,classificacao`, com `PHISHING`, `LEGITIMO` ou `INVALIDO` por linha. O ZIP contém o CSV preparado e o modelo para execução imediata após instalar as dependências.

### Correr os três modelos no dataset

Depois da instalação, a partir da raiz do projeto, usa o CSV preparado em `data/urls.csv`. Um comando treina e avalia a referência da classe maioritária, a regressão logística e a árvore de decisão nas mesmas partições por domínio. O programa escolhe o modelo final na validação e guarda-o em `models/detector.joblib`.

```powershell
.\.venv\Scripts\python.exe -m src.train
Import-Csv results/teste.csv | Format-Table modelo,precisao,recall,f1,ap
```

A tabela apresenta as métricas sobre os domínios reservados para teste. As colunas correspondem à precisão, ao recall, ao F1 e à precisão média (AP) para phishing. A execução também regenera a matriz de confusão, os resultados de robustez em `results/metrics.json` e a lista de domínios de cada partição em `results/dominios.csv`.

### Gerar uma previsão para cada URL

Para aplicar o modelo guardado a todo o dataset, usa a CLI em lote. O ficheiro de saída mantém a ordem das entradas e contém as colunas `url` e `classificacao`.

```powershell
.\.venv\Scripts\python.exe -m src.app --file data/urls.csv | Set-Content -Encoding utf8 previsoes.csv
Import-Csv previsoes.csv | Select-Object -First 5
```

Estas previsões incluem os URLs usados no treino. Para comparar a capacidade de generalização dos três modelos, usa a tabela de teste da secção anterior.

### Voltar a preparar os dados

O CSV preparado está incluído no repositório e no ZIP. Para o reconstruir a partir da fonte, executa:

```powershell
.\.venv\Scripts\python.exe scripts/download_data.py
```

O script obtém os dados do depósito público. Se o depósito não devolver o CSV esperado, usa uma [cópia alternativa](https://github.com/elaaatif/DATA-MINING-PhiUSIIL-Phishing-URL/blob/main/PhiUSIIL_Phishing_URL_Dataset.csv), repõe os fins de linha originais e verifica o SHA-256 dos autores. Se já tiveres o CSV original, podes usar `scripts/download_data.py --csv "caminho/para/PhiUSIIL_Phishing_URL_Dataset.csv"`.

## Uso de IA e referências

Para a realização deste projeto foi utilizado, na sua maioria, o ChatGPT Codex.
O Codex auxiliou na seleção e preparação dos dados, melhoramento do código da aplicação e das experiências, execução dos testes, análise de resultados e melhoramento de textos no relatório. Nós, os autores, admitimos toda a responsabilidade pelo código e texto entregues neste projeto.

- [Prasad e Chandra, dados e licença](https://data.mendeley.com/datasets/shwpxscxy2/2)
- [scikit-learn, modelos e métricas](https://scikit-learn.org/stable/)
- [tldextract e lista de sufixos públicos](https://github.com/john-kurkowski/tldextract)
- [joblib, persistência do modelo](https://joblib.readthedocs.io/) e [Matplotlib, figura](https://matplotlib.org/)
- [Enunciado do Projeto 1](https://github.com/detiuaveiro/aas/blob/main/projects/project01.md)
