"""
CAÇA-BUGS: ORDENAÇÃO EFICIENTE  (versão pixel/retrô - tkinter, sem instalar nada)
---------------------------------------------------------------------------------
Funciona em qualquer Python 3 recente (inclusive 3.14). Só usa a biblioteca padrão.

Executar:  python jogo_ordenacao.py

Objetivo: ordenar as barras de "H" (menor -> maior) com o MENOR número de trocas
possível, enquanto inimigos ||=@=|| atacam a sua seta do mouse.
Entre as fases há um MINIGAME: uma pergunta de complexidade computacional com 3
opções (acertar dá pontos e recupera vida).

Menu inicial: 1 Jogar | 2 Instruções | 3 Conhecimento
O "Conhecimento" traz o conteúdo teórico em linguagem simples, com exemplos:
Conhecimento Prévio e Conhecimento do Tema (do básico ao avançado).

Controles
  Mouse         -> é o seu avatar (seta com hitbox circular na ponta)
  Clique        -> clique numa barra e depois em outra para trocá-las
  H             -> dica: mostra a próxima troca ótima (conta como +1 troca)
  P             -> pausa (dá acesso às Instruções e ao Conhecimento)
  I / K         -> Instruções / Conhecimento (menu, pausa, fim de fase, game over)
  F1            -> mostra/oculta as hitboxes
  ESPAÇO        -> avançar (fim de fase / depois de responder o quiz)
  1 / 2 / 3     -> responder o quiz (ou clique na opção)
  R / M         -> reiniciar / voltar ao menu (após game over)
  ESC           -> voltar (ajuda e pausa) ou fechar o jogo

Power-up (estrela amarela): invulnerabilidade por 6s; a seta mata os inimigos
ao encostar neles.
"""
import colorsys
import math
import random
import textwrap
import time
import tkinter as tk

W, H = 1000, 720
FPS = 60

FONT = "Courier New"          # fonte monoespaçada (visual retrô)
F_BIG = (FONT, -46, "bold")
F_MED = (FONT, -22, "bold")
F_SM = (FONT, -15, "bold")
F_ENEMY = (FONT, -20, "bold")
F_BAR = (FONT, -15, "bold")

# Barras feitas de "H"
CW, CH = 9, 16                # largura/altura de cada célula "H" em pixels
MAX_N = 14                    # nº máximo de barras (altura = valor * CH)
BAR_BASE = H - 22
BAR_LEFT = 40
BAR_RIGHT = W - 40
BAR_TOP = BAR_BASE - MAX_N * CH - 30   # topo da área clicável/painel

HIT_R = 9                     # raio da hitbox circular da seta
ENEMY_TEXTS = ("||=@=||", r"\\=@=//")  # dois quadros de animação (asas)
ENEMY_HW, ENEMY_HH = 40, 10   # meia-largura/altura da hitbox do inimigo

BG = "#0b0c16"
GRID = "#12142a"


def hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))


# ----------------------------------------------------------------------------
# Sprites em pixel art (cada "X" vira um quadrado)
# ----------------------------------------------------------------------------
SPR_ARROW = [
    "X",
    "XX",
    "XOX",
    "XOOX",
    "XOOOX",
    "XOOOOX",
    "XOOOOOX",
    "XOOOOOOX",
    "XOOOOOOOX",
    "XOOOOOOOOX",
    "XOOOOOXXXXX",
    "XOOXOOX",
    "XOX XOOX",
    "XX  XOOX",
    "X    XOOX",
    "     XOOX",
    "      XX",
]
SPR_STAR = [
    "....X....",
    "....X....",
    "...XXX...",
    "XXXXXXXXX",
    ".XXXXXXX.",
    "..XXXXX..",
    ".XXX.XXX.",
    ".XX...XX.",
    ".X.....X.",
]
SPR_HEART = [
    ".XX.XX.",
    "XXXXXXX",
    "XXXXXXX",
    ".XXXXX.",
    "..XXX..",
    "...X...",
]


def sprite(c, rows, x, y, px, fill, outline=None, flip_o=None):
    """Desenha um sprite. 'X' = cor principal, 'O' = cor interna (flip_o)."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "X":
                col = outline if outline else fill
            elif ch == "O":
                col = flip_o or fill
            else:
                continue
            c.create_rectangle(x + i * px, y + j * px, x + (i + 1) * px, y + (j + 1) * px,
                               fill=col, outline="")


# ----------------------------------------------------------------------------
# Banco de perguntas: (pergunta, resposta correta, errada 1, errada 2, explicação)
# ----------------------------------------------------------------------------
QUESTIONS = [
    ("Qual a complexidade da busca binária em um array ordenado?",
     "O(log n)", "O(n)", "O(n²)",
     "A cada passo o espaço de busca cai pela metade: log2(n) passos."),
    ("Qual o pior caso do Bubble Sort?",
     "O(n²)", "O(n log n)", "O(n)",
     "Dois laços aninhados comparam pares: cerca de n²/2 comparações."),
    ("Qual a complexidade de tempo do Merge Sort?",
     "O(n log n)", "O(n²)", "O(log n)",
     "Divide em log n níveis e cada nível faz uma intercalação de custo n."),
    ("Qual o custo de acessar um elemento de um array pelo índice?",
     "O(1)", "O(n)", "O(log n)",
     "O endereço é calculado direto: base + índice * tamanho."),
    ("Qual o pior caso da busca linear?",
     "O(n)", "O(1)", "O(log n)",
     "Se o item é o último (ou não existe), todos os n itens são visitados."),
    ("Dois laços 'for' aninhados, cada um indo de 0 até n. Qual a complexidade?",
     "O(n²)", "O(n)", "O(log n)",
     "n iterações externas * n iterações internas = n²."),
    ("Qual a complexidade média do Quick Sort?",
     "O(n log n)", "O(n²)", "O(n)",
     "Com bons pivôs a partição divide ao meio. O pior caso (pivô ruim) é O(n²)."),
    ("Qual o melhor caso do Insertion Sort (array já ordenado)?",
     "O(n)", "O(n²)", "O(log n)",
     "Cada elemento é comparado só uma vez e nenhum precisa ser deslocado."),
    ("O Fibonacci recursivo ingênuo fib(n) = fib(n-1) + fib(n-2) é aproximadamente...",
     "O(2^n)", "O(n)", "O(n²)",
     "Cada chamada gera duas outras: a árvore de chamadas cresce exponencialmente."),
    ("O que a notação Big-O descreve?",
     "Um limite superior do crescimento do custo",
     "O tempo exato em segundos",
     "A quantidade de linhas do código",
     "Big-O ignora constantes e mostra como o custo cresce quando n cresce."),
    ("Para n muito grande, qual cresce MAIS rápido?",
     "O(2^n)", "O(n²)", "O(n log n)",
     "Exponencial supera qualquer polinômio quando n é grande."),
    ("Qual a complexidade média de buscar uma chave em uma tabela hash?",
     "O(1)", "O(n)", "O(log n)",
     "Com uma boa função hash, a chave cai direto no bucket certo."),
    ("Qual a complexidade do Heap Sort?",
     "O(n log n)", "O(n²)", "O(n)",
     "n inserções/remoções no heap, cada uma custando log n."),
    ("Qual o melhor caso do Selection Sort?",
     "O(n²)", "O(n)", "O(1)",
     "Ele sempre procura o mínimo no resto do array, mesmo se já estiver ordenado."),
    ("No jogo: o mínimo de trocas para ordenar uma permutação de n itens é...",
     "n - (número de ciclos)", "n²", "n log n",
     "Cada troca bem feita une/quebra ciclos. Contar os ciclos custa só O(n)."),
    ("Qual o uso extra de memória do Merge Sort (intercalação em array)?",
     "O(n)", "O(1)", "O(log n)",
     "Ele precisa de um vetor auxiliar do tamanho da entrada."),
    ("Como se simplifica O(3n + 10)?",
     "O(n)", "O(3n)", "O(n + 10)",
     "Big-O descarta constantes multiplicativas e termos de ordem menor."),
    ("Qual a complexidade de inserir no início de uma lista encadeada?",
     "O(1)", "O(n)", "O(n log n)",
     "Basta criar o nó e apontar a cabeça da lista para ele."),
    ("Qual o pior caso do Quick Sort?",
     "O(n²)", "O(n log n)", "O(n)",
     "Pivôs sempre mínimo/máximo geram partições desbalanceadas (n + n-1 + ...)."),
    ("Qual a complexidade de espaço de uma recursão que desce n níveis?",
     "O(n)", "O(1)", "O(log n)",
     "Cada chamada ocupa um quadro na pilha, então n níveis = n quadros."),
]


# ----------------------------------------------------------------------------
# Telas de ajuda: "Instruções" e "Conhecimento" (conteúdo teórico com exemplos)
#   Cada página: título, nível, parágrafos (body), caixa de exemplo (box) e referência.
#   O texto usa fonte monoespaçada, então a quebra de linha é feita em caracteres.
# ----------------------------------------------------------------------------
TXT_LH = 20          # altura de uma linha de texto (px)
BODY_CHARS = 70      # caracteres por linha no corpo do texto
BOX_CHARS = 68       # caracteres por linha dentro da caixa de exemplo
MAX_PAGE_H = 430     # altura máxima (px) do corpo + caixa de uma página

GROUP_NAMES = {"prev": "CONHECIMENTO PRÉVIO", "tema": "CONHECIMENTO DO TEMA", "help": "COMO JOGAR"}
LEVEL_COLORS = {"prev": "#4dd2ff", "basic": "#4dff88", "mid": "#ffe678", "adv": "#ff6b81",
                "help": "#4dd2ff", "read": "#b4bedc"}
LEVEL_TAGS = {
    "prev": "CONHECIMENTO PRÉVIO",
    "basic": "CONHECIMENTO DO TEMA  ·  BÁSICO",
    "mid": "CONHECIMENTO DO TEMA  ·  INTERMEDIÁRIO",
    "adv": "CONHECIMENTO DO TEMA  ·  AVANÇADO",
    "help": "INSTRUÇÕES",
    "read": "CONHECIMENTO DO TEMA  ·  LEITURAS",
}

REF_SIPSER = "Ref.: SIPSER (2007), cap. 7 (complexidade de tempo)"

KNOW_PAGES = [
    # ---------------- Conhecimento prévio ----------------
    {"group": "prev", "level": "prev", "short": "O que é um algoritmo",
     "title": "O que é um algoritmo",
     "body": ["Um algoritmo é uma sequência de passos bem definidos para resolver um problema, como uma receita de bolo. Ele recebe uma entrada, executa os passos e devolve uma saída.",
              "Um bom algoritmo sempre termina e dá a resposta certa para qualquer entrada válida."],
     "box": ("Exemplo: achar o maior número de uma lista",
             ["entrada: [4, 9, 2, 7]",
              "1. guarde o primeiro número como o maior (4)",
              "2. compare cada número seguinte com o maior",
              "3. se for maior que ele, passa a ser o novo maior",
              "saída: 9"])},
    {"group": "prev", "level": "prev", "short": "Entrada e tamanho n",
     "title": "Entrada e tamanho n",
     "body": ["O tempo de um algoritmo depende do tamanho da entrada, que chamamos de n. Numa lista, n é a quantidade de itens; no nosso jogo, n é a quantidade de barras.",
              "Em complexidade, a pergunta é: se n crescer, quanto cresce o trabalho?"],
     "box": ("Exemplo: procurar um nome numa lista",
             ["n = 10 nomes         ->  até 10 olhadas",
              "n = 1.000 nomes      ->  até 1.000 olhadas",
              "n = 1.000.000 nomes  ->  até 1.000.000 olhadas",
              "O trabalho cresce junto com n."])},
    {"group": "prev", "level": "prev", "short": "Contar passos, não tempo",
     "title": "Contar passos, não tempo",
     "body": ["Medir em segundos depende do computador, da linguagem e até do momento. Por isso contamos operações básicas, como comparações, somas e trocas.",
              "Assim, a análise vale para qualquer máquina."],
     "box": ("Exemplo: somar os itens de uma lista",
             ["soma = 0                  # 1 passo",
              "for x in lista:           # repete n vezes",
              "    soma = soma + x       # 1 passo por volta",
              "Total: cerca de n + 1 passos."])},
    {"group": "prev", "level": "prev", "short": "Vetores e índices",
     "title": "Vetores e índices",
     "body": ["Um vetor (array) guarda os itens lado a lado na memória, cada um com uma posição, o índice, que começa em 0. Ir direto a uma posição custa sempre o mesmo, seja qual for o tamanho do vetor.",
              "No jogo, as barras formam um vetor: trocar duas barras é trocar dois itens de posição."],
     "box": ("Exemplo: trocar dois itens",
             ["v = [3, 1, 2]",
              "v[0], v[1] = v[1], v[0]    # troca",
              "agora v = [1, 3, 2]",
              "Acessar v[0] ou v[1000000] custa o mesmo: 1 passo."])},
    {"group": "prev", "level": "prev", "short": "Logaritmo (base 2)",
     "title": "Logaritmo e potências de 2",
     "body": ["O logaritmo na base 2 responde: quantas vezes preciso dividir n ao meio para chegar a 1? É assim que a busca binária funciona.",
              "Ele cresce muito devagar: para um milhão de itens, são só cerca de 20 divisões."],
     "box": ("Exemplo: dividindo ao meio",
             ["n = 8:    8 -> 4 -> 2 -> 1         = 3 divisões (log2 8 = 3)",
              "n = 16:   16 -> 8 -> 4 -> 2 -> 1   = 4 divisões (log2 16 = 4)",
              "n = 1.000.000: cerca de 20 divisões",
              "Cada vez que n dobra, soma-se só 1 divisão."])},
    # ---------------- Conhecimento do tema: básico ----------------
    {"group": "tema", "level": "basic", "short": "O que é complexidade",
     "title": "O que é complexidade computacional",
     "body": ["Complexidade computacional mede quantos recursos um algoritmo gasta à medida que a entrada cresce. Os dois recursos principais são o tempo (número de passos) e a memória (espaço extra usado).",
              "Ela não diz qual algoritmo vence em um teste isolado, e sim como cada um se comporta quando n fica grande."],
     "box": ("Exemplo: dois jeitos de achar um nome",
             ["Busca linear:   olha item por item       ->  até n passos",
              "Busca binária:  divide a lista ao meio   ->  cerca de log2(n)",
              "(a busca binária exige a lista ordenada)"]),
     "ref": REF_SIPSER},
    {"group": "tema", "level": "basic", "short": "Notação O-grande (Big-O)",
     "title": "Notação O-grande (Big-O)",
     "body": ["A notação O-grande descreve como o custo cresce com n. Ela mostra só o termo que mais pesa e ignora constantes. É um limite superior: para n grande, o algoritmo não gasta mais que isso.",
              "Regra prática: 1) tire as constantes; 2) fique com o termo que mais cresce."],
     "box": ("Exemplo: simplificando",
             ["3n + 10          ->  O(n)",
              "n² + 5n + 2      ->  O(n²)",
              "100              ->  O(1)    (não depende de n)",
              "2n² + n log n    ->  O(n²)"]),
     "ref": REF_SIPSER},
    {"group": "tema", "level": "basic", "short": "Classes de crescimento",
     "title": "Classes de crescimento",
     "body": ["Estas são as ordens de crescimento mais comuns, da mais barata para a mais cara. Quanto mais abaixo na tabela, mais rápido o custo explode: dobrar n em O(n²) quadruplica o trabalho."],
     "box": ("Passos para n = 10 e para n = 100",
             ["Classe       Exemplo típico             n = 10     n = 100",
              "O(1)         acesso por índice               1           1",
              "O(log n)     busca binária                   3           7",
              "O(n)         busca linear                   10         100",
              "O(n log n)   Merge Sort                     33         664",
              "O(n²)        Bubble Sort                   100      10.000",
              "O(2^n)       todos os subconjuntos       1.024      ~10^30"]),
     "ref": REF_SIPSER},
    # ---------------- Conhecimento do tema: intermediário ----------------
    {"group": "tema", "level": "mid", "short": "Melhor, pior e médio",
     "title": "Melhor, pior e médio caso",
     "body": ["O mesmo algoritmo pode gastar passos diferentes conforme a entrada. O melhor caso é a entrada mais favorável; o pior caso, a mais desfavorável; o caso médio, o que se espera de entradas comuns.",
              "O pior caso é o mais usado, porque dá um teto: o algoritmo nunca faz pior que isso."],
     "box": ("Exemplo: busca linear por 7",
             ["[7, 3, 9, 1]   achou na 1ª olhada     melhor caso: 1 passo",
              "[3, 9, 1, 7]   achou na última        pior caso: n passos",
              "[3, 9, 1, 5]   o 7 não existe         pior caso: n passos"])},
    {"group": "tema", "level": "mid", "short": "Busca linear x binária",
     "title": "Busca linear x busca binária",
     "body": ["A busca linear percorre a lista toda: O(n). A busca binária compara com o item do meio e descarta metade a cada passo: O(log n). Mas ela só funciona se a lista estiver ordenada.",
              "Como ordenar custa caro, a binária compensa quando se busca muitas vezes."],
     "box": ("Exemplo: procurar 23 em [2, 5, 8, 12, 16, 23, 38, 56]",
             ["1) item do meio = 12  ->  23 é maior, descarta a metade esquerda",
              "2) item do meio = 23  ->  achou!",
              "Linear: 6 olhadas. Binária: 2.",
              "Com 1.000.000 de itens: até 1.000.000 contra cerca de 20."])},
    {"group": "tema", "level": "mid", "short": "Algoritmos de ordenação",
     "title": "Algoritmos de ordenação",
     "body": ["Ordenar é colocar os itens em ordem. Cada algoritmo tem um custo diferente, e é isso que o jogo treina: algumas estratégias fazem trocas demais.",
              "O melhor caso O(n) do Bubble Sort vale na versão que para quando não há trocas."],
     "box": ("Custo de tempo",
             ["Algoritmo        Melhor      Médio       Pior",
              "Bubble Sort      O(n)        O(n²)       O(n²)",
              "Selection Sort   O(n²)       O(n²)       O(n²)",
              "Insertion Sort   O(n)        O(n²)       O(n²)",
              "Merge Sort       O(n log n)  O(n log n)  O(n log n)",
              "Quick Sort       O(n log n)  O(n log n)  O(n²)",
              "Heap Sort        O(n log n)  O(n log n)  O(n log n)"])},
    {"group": "tema", "level": "mid", "short": "Espaço e recursão",
     "title": "Espaço e recursão",
     "body": ["Além do tempo, contamos a memória extra. O Merge Sort usa um vetor auxiliar de tamanho n: espaço O(n). O Insertion Sort ordena no próprio vetor: espaço extra O(1).",
              "Na recursão, cada chamada fica empilhada até terminar. Se a recursão desce n níveis, a pilha ocupa espaço O(n)."],
     "box": ("Exemplo: fatorial recursivo",
             ["def fat(n):",
              "    if n <= 1: return 1",
              "    return n * fat(n - 1)",
              "fat(5) empilha 5 chamadas: tempo O(n) e espaço O(n)."])},
    # ---------------- Conhecimento do tema: avançado ----------------
    {"group": "tema", "level": "adv", "short": "Recorrências simples",
     "title": "Recorrências simples",
     "body": ["Algoritmos que se dividem em partes têm o custo descrito por uma recorrência: o trabalho de dividir e juntar, mais o custo de resolver cada parte.",
              "Resolvendo a fórmula, obtemos o Big-O."],
     "box": ("Duas recorrências clássicas",
             ["Busca binária:  T(n) = T(n/2) + 1     ->  O(log n)",
              "Merge Sort:     T(n) = 2T(n/2) + n    ->  O(n log n)",
              "Por quê? O Merge Sort tem log2(n) níveis e cada nível faz",
              "cerca de n passos de intercalação: n x log n."])},
    {"group": "tema", "level": "adv", "short": "Ω, Θ e limites",
     "title": "Ω, Θ e limites",
     "body": ["O-grande é o teto. A notação Ω (ômega) é o piso: o algoritmo gasta pelo menos isso. A notação Θ (teta) vale quando teto e piso têm a mesma ordem, ou seja, o crescimento é exato."],
     "box": ("Exemplo: Insertion Sort",
             ["Melhor caso:  Θ(n)    (lista já ordenada)",
              "Pior caso:    Θ(n²)   (lista em ordem inversa)",
              "Dizer só 'é O(n²)' vale para os dois casos, mas esconde que",
              "no melhor caso ele é bem mais rápido."])},
    {"group": "tema", "level": "adv", "short": "Limite das ordenações",
     "title": "O limite das ordenações por comparação",
     "body": ["Algoritmos que ordenam apenas comparando itens (Merge, Quick, Heap) não conseguem fazer melhor que n log n no pior caso. É um limite teórico, e não uma falha dos algoritmos.",
              "Por isso Merge Sort e Heap Sort são considerados ótimos entre os de comparação."],
     "box": ("Intuição",
             ["Existem n! ordens possíveis para n itens.",
              "Cada comparação tem 2 respostas e corta as opções pela metade,",
              "no máximo. Logo, são precisos ao menos log2(n!) passos,",
              "que é da ordem de n log n.",
              "n = 3: 3! = 6 ordens -> ao menos 3 comparações (log2 6 ≈ 2,6)"])},
    {"group": "tema", "level": "adv", "short": "Classes P e NP",
     "title": "Classes P e NP",
     "body": ["P reúne os problemas que um computador resolve em tempo polinomial (como n ou n²). NP reúne os problemas cuja solução, uma vez proposta, pode ser verificada em tempo polinomial, mesmo que achá-la pareça muito difícil.",
              "Saber se todo problema de NP também está em P é a pergunta aberta mais famosa da área: P versus NP."],
     "box": ("Exemplo: Sudoku",
             ["Verificar um tabuleiro preenchido: rápido (olhar linhas,",
              "colunas e blocos).",
              "Descobrir a solução de um tabuleiro grande: pode exigir testar",
              "muitas possibilidades, em geral crescendo como 2^n."]),
     "ref": "Ref.: SIPSER (2007), cap. 7 (as classes P e NP)"},
    {"group": "tema", "level": "adv", "short": "Ligação com o jogo",
     "title": "Ligação com o jogo",
     "body": ["No jogo, ordenar com o mínimo de trocas tem resposta exata: n menos o número de ciclos da permutação. Contar os ciclos custa só O(n).",
              "A dica (tecla H) segue a ideia do Selection Sort: põe no primeiro lugar errado o valor que deveria estar ali. Assim, nunca há troca desperdiçada."],
     "box": ("Exemplo do jogo: 5 4 3 2 1",
             ["ciclos: (1 5), (2 4) e (3)  ->  3 ciclos",
              "mínimo = 5 - 3 = 2 trocas  (5 <-> 1  e  4 <-> 2)",
              "Bubble Sort (só vizinhos): 10 trocas",
              "Mesma tarefa, custos muito diferentes!"])},
    {"group": "tema", "level": "read", "short": "Para estudar mais",
     "title": "Para estudar mais",
     "body": ["Leituras usadas na disciplina:",
              "SIPSER, M. Introdução à Teoria da Computação. 2. ed. São Paulo: Cengage, 2007.",
              "CASTRO, L. N. de. Fundamentos Teóricos da Computação. Material didático. Universidade Presbiteriana Mackenzie, 2015.",
              "CORREIA, A. D. P. Teoria da Computação. Universidade de Coimbra, 2009.",
              "DIVÉRIO, T. A.; MENEZES, P. B. Teoria da Computação: Máquinas Universais e Computabilidade. Porto Alegre: Sagra Luzzatto, 1999.",
              "Para fixar: volte ao jogo, ordene com o mínimo de trocas e responda o quiz."]},
]

HELP_PAGES = [
    {"group": "help", "level": "help", "short": "Objetivo e controles",
     "title": "Objetivo e controles",
     "body": ["Ordene as barras de H, da menor para a maior, usando o menor número de trocas possível. Enquanto isso, desvie dos bugs voadores com a seta do mouse: cada contato custa uma vida.",
              "Um clique seleciona uma barra e o seguinte troca as duas de lugar."],
     "box": ("Controles",
             ["Mouse      move a seta (seu avatar)",
              "Clique     1º clique seleciona a barra, 2º clique troca",
              "H          dica: mostra a próxima troca ótima (conta +1 troca)",
              "P          pausa (e acesso a Instruções e Conhecimento)",
              "F1         mostra as hitboxes",
              "ESPAÇO     avança (fim de fase e depois do quiz)",
              "1, 2, 3    respondem o quiz",
              "K          abre o Conhecimento (menu, pausa e fim de fase)",
              "ESC        volta / fecha o jogo"])},
    {"group": "help", "level": "help", "short": "Pontos, perigos e quiz",
     "title": "Pontos, perigos e quiz",
     "body": ["PONTOS: o bônus da fase depende da eficiência = mínimo ÷ (trocas + dicas). Com 100% você ganha 1000 pontos, mais 100 por fase.",
              "PERIGOS: os bugs ||=@=|| vermelhos perseguem a seta e os roxos quicam pelas bordas. São 3 vidas (máximo 5), com 1,5 s de proteção após cada dano.",
              "ESTRELA: 6 s de invulnerabilidade; encostar nos bugs os elimina (+50).",
              "QUIZ: ao fim de cada fase, uma pergunta de complexidade. Acertar dá +300 pontos e +1 vida; errar não tira nada e mostra a explicação.",
              "DICA: no fim da fase, aperte K e estude no Conhecimento antes do quiz."]},
]


def page_rows(page):
    """Linhas do corpo da página: textos já quebrados e None para o espaço entre parágrafos."""
    rows = []
    for k, para in enumerate(page.get("body", [])):
        if k:
            rows.append(None)
        rows.extend(textwrap.wrap(para, BODY_CHARS))
    return rows


def page_height(page):
    """Altura (px) que o corpo e a caixa de exemplo ocupam."""
    h = sum(10 if r is None else TXT_LH for r in page_rows(page))
    if page.get("box"):
        h += 18 + 30 + len(page["box"][1]) * TXT_LH + 14
    return h


# ----------------------------------------------------------------------------
# Lógica do quebra-cabeça de ordenação
# ----------------------------------------------------------------------------
def min_swaps(arr):
    """Mínimo de trocas para ordenar uma permutação 1..N = N - nº de ciclos."""
    n = len(arr)
    visited = [False] * n
    cycles = 0
    for i in range(n):
        if not visited[i]:
            cycles += 1
            j = i
            while not visited[j]:
                visited[j] = True
                j = arr[j] - 1
    return n - cycles


def next_optimal_swap(arr):
    for i, v in enumerate(arr):
        if v != i + 1:
            return i, arr.index(i + 1)
    return None


def new_shuffle(n):
    arr = list(range(1, n + 1))
    while arr == sorted(arr):
        random.shuffle(arr)
    return arr


def circle_hits_rect(cx, cy, r, rx, ry, hw, hh):
    dx = max(abs(cx - rx) - hw, 0)
    dy = max(abs(cy - ry) - hh, 0)
    return dx * dx + dy * dy < r * r


# ----------------------------------------------------------------------------
# Entidades
# ----------------------------------------------------------------------------
class Enemy:
    def __init__(self, kind, level, avoid):
        self.kind = kind  # 'bouncer' ou 'hunter'
        self.hw, self.hh = ENEMY_HW, ENEMY_HH
        while True:
            self.x = random.uniform(60, W - 60)
            self.y = random.uniform(40, H - 120)
            if math.hypot(self.x - avoid[0], self.y - avoid[1]) > 250:
                break
        ang = random.uniform(0, math.tau)
        sp = random.uniform(100, 180) + level * 6
        self.vx, self.vy = math.cos(ang) * sp, math.sin(ang) * sp
        self.max_speed = min(120 + level * 14, 230)
        self.phase = random.uniform(0, 10)

    def update(self, dt, target):
        self.phase += dt * 6
        if self.kind == "hunter":
            dx, dy = target[0] - self.x, target[1] - self.y
            d = math.hypot(dx, dy) or 1
            self.vx += dx / d * 260 * dt
            self.vy += dy / d * 260 * dt
            sp = math.hypot(self.vx, self.vy)
            if sp > self.max_speed:
                self.vx *= self.max_speed / sp
                self.vy *= self.max_speed / sp
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.x < self.hw:
            self.x, self.vx = self.hw, abs(self.vx)
        if self.x > W - self.hw:
            self.x, self.vx = W - self.hw, -abs(self.vx)
        if self.y < self.hh:
            self.y, self.vy = self.hh, abs(self.vy)
        if self.y > H - self.hh:
            self.y, self.vy = H - self.hh, -abs(self.vy)

    def draw(self, c, show_hitbox=False):
        txt = ENEMY_TEXTS[int(self.phase) % 2]
        col = "#ff4d63" if self.kind == "hunter" else "#b46cff"
        x, y = round(self.x), round(self.y)
        c.create_text(x + 2, y + 2, text=txt, font=F_ENEMY, fill="#000000")
        c.create_text(x, y, text=txt, font=F_ENEMY, fill=col)
        if show_hitbox:
            c.create_rectangle(x - self.hw, y - self.hh, x + self.hw, y + self.hh,
                               outline="#ff9a00")


class PowerUp:
    def __init__(self):
        self.x = random.uniform(80, W - 80)
        self.y = random.uniform(80, BAR_TOP - 60)
        ang = random.uniform(0, math.tau)
        self.vx, self.vy = math.cos(ang) * 40, math.sin(ang) * 40
        self.life = 10.0
        self.r = 14

    def update(self, dt):
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not (60 < self.x < W - 60):
            self.vx *= -1
        if not (60 < self.y < BAR_TOP - 40):
            self.vy *= -1

    def draw(self, c, t):
        if self.life < 3 and int(t * 8) % 2 == 0:
            return
        px = 3
        bob = round(math.sin(t * 5) * 3)
        w = len(SPR_STAR[0]) * px
        sprite(c, SPR_STAR, round(self.x - w / 2), round(self.y - w / 2) + bob, px, "#ffd700")


# ----------------------------------------------------------------------------
# Jogo
# ----------------------------------------------------------------------------
class Game:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Caça-Bugs: Ordenação Eficiente")
        self.root.resizable(False, False)
        self.c = tk.Canvas(self.root, width=W, height=H, bg=BG,
                           highlightthickness=0, cursor="none")
        self.c.pack()

        self.mx, self.my = W // 2, H // 2
        self.show_hitbox = False
        self.quiz_pool = []
        self.quiz = None
        self.c.bind("<Motion>", self.on_motion)
        self.c.bind("<Button-1>", self.on_click)
        self.root.bind("<KeyPress>", self.on_key)
        self.c.focus_set()

        # telas de ajuda (Instruções / Conhecimento) e navegação
        self.info_page = 0
        self.back_state = "menu"

        self.reset()
        self.state = "menu"   # o jogo abre no menu inicial
        self.last = time.perf_counter()
        self.tick()

    # -- estado -------------------------------------------------------------
    def reset(self):
        self.level = 1
        self.score = 0
        self.lives = 3
        self.state = "play"
        self.start_level()

    def start_level(self):
        self.n = min(6 + self.level * 2, MAX_N)
        self.arr = new_shuffle(self.n)
        self.optimal = min_swaps(self.arr)
        self.swaps = 0
        self.hints = 0
        self.selected = None
        self.hint_pair = None
        self.hint_t = 0
        self.t = 0.0
        self.enemies = [
            Enemy("hunter" if i % 2 == 0 else "bouncer", self.level, (self.mx, self.my))
            for i in range(min(3 + self.level, 10))
        ]
        self.respawns = []
        self.powerups = []
        self.next_power = random.uniform(5, 9)
        self.inv = 0.0
        self.hit_cd = 0.0
        self.shake = 0.0
        self.particles = []

    # -- quiz ---------------------------------------------------------------
    def start_quiz(self):
        if not self.quiz_pool:
            self.quiz_pool = list(range(len(QUESTIONS)))
            random.shuffle(self.quiz_pool)
        q, right, w1, w2, expl = QUESTIONS[self.quiz_pool.pop()]
        opts = [right, w1, w2]
        random.shuffle(opts)
        self.quiz = {"q": q, "opts": opts, "correct": opts.index(right),
                     "expl": expl, "chosen": None}
        self.state = "quiz"

    def answer_quiz(self, idx):
        qz = self.quiz
        if qz is None or qz["chosen"] is not None or not (0 <= idx < 3):
            return
        qz["chosen"] = idx
        if idx == qz["correct"]:
            self.score += 300
            if self.lives < 5:
                self.lives += 1
            qz["msg"] = "CORRETO!  +300 pontos  e +1 vida"
        else:
            qz["msg"] = "Errou! Sem punição, mas fica a lição:"

    def quiz_option_rect(self, i):
        return 130, 300 + i * 84, W - 130, 300 + i * 84 + 66

    # -- entrada ------------------------------------------------------------
    def on_motion(self, e):
        self.mx, self.my = e.x, e.y

    def on_click(self, e):
        self.mx, self.my = e.x, e.y
        if self.state in ("menu", "pause"):
            for key, _label, (x1, y1, x2, y2) in self.menu_buttons():
                if x1 <= e.x <= x2 and y1 <= e.y <= y2:
                    self.press_menu_key(key)
                    break
            return
        if self.state in ("help", "know"):
            self.click_info(e.x, e.y)
            return
        if self.state == "quiz":
            for i in range(3):
                x1, y1, x2, y2 = self.quiz_option_rect(i)
                if x1 <= e.x <= x2 and y1 <= e.y <= y2:
                    self.answer_quiz(i)
            return
        if self.state != "play":
            return
        i = self.bar_at(e.x, e.y)
        if i is None or not (0 <= i < self.n):
            self.selected = None
            return
        if self.selected is None:
            self.selected = i
        elif self.selected == i:
            self.selected = None
        else:
            j = self.selected
            self.arr[i], self.arr[j] = self.arr[j], self.arr[i]
            self.swaps += 1
            self.selected = None
            self.hint_pair = None
            for k in (i, j):
                x1, y1, x2, _ = self.bar_box(k)
                self.burst((x1 + x2) / 2, y1, "#78ffa0", 8)
            if self.arr == sorted(self.arr):
                self.finish_level()

    def on_key(self, e):
        k = e.keysym
        kl = k.lower()
        if k == "F1":
            self.show_hitbox = not self.show_hitbox
            return

        # telas de ajuda: navegar pelas páginas, trocar de tela ou voltar
        if self.state in ("help", "know"):
            last = len(self.info_pages()) - 1
            if k == "Escape":
                self.close_info()
            elif k in ("Left", "Prior", "Up"):
                self.info_page = max(0, self.info_page - 1)
            elif k in ("Right", "Next", "Down", "space"):
                self.info_page = min(last, self.info_page + 1)
            elif k == "Home":
                self.info_page = 0
            elif k == "End":
                self.info_page = last
            elif kl == "i":
                self.open_info("help")
            elif kl == "k":
                self.open_info("know")
            return

        if k == "Escape":
            if self.state == "pause":
                self.state = "play"
            else:
                self.root.destroy()
        elif self.state == "menu":
            if k == "Return":
                self.reset()
            elif k in ("1", "2", "3"):
                self.press_menu_key(k)
            elif kl in ("i", "k"):
                self.open_info("help" if kl == "i" else "know")
        elif self.state == "pause":
            if kl in ("p", "i", "k", "m"):
                self.press_menu_key(kl)
        elif self.state == "play":
            if kl == "h":
                pair = next_optimal_swap(self.arr)
                if pair:
                    self.hint_pair = pair
                    self.hint_t = 2.5
                    self.hints += 1
            elif kl == "p":
                self.state = "pause"
        elif self.state == "level_done":
            if k == "space":
                self.start_quiz()
            elif kl in ("i", "k"):
                self.open_info("help" if kl == "i" else "know")
        elif self.state == "quiz":
            if k == "space" and self.quiz["chosen"] is not None:
                self.level += 1
                self.state = "play"
                self.start_level()
            elif k in ("1", "2", "3"):
                self.answer_quiz(int(k) - 1)
        elif self.state == "gameover":
            if kl == "r":
                self.reset()
            elif kl == "m":
                self.state = "menu"
            elif kl in ("i", "k"):
                self.open_info("help" if kl == "i" else "know")

    # -- menu, pausa e telas de ajuda ---------------------------------------
    def menu_buttons(self):
        """Botões do menu inicial e da pausa: (tecla, rótulo, retângulo)."""
        if self.state == "menu":
            items, y0 = [("1", "JOGAR"), ("2", "INSTRUÇÕES"), ("3", "CONHECIMENTO")], 300
        else:
            items, y0 = [("P", "CONTINUAR"), ("I", "INSTRUÇÕES"), ("K", "CONHECIMENTO"),
                         ("M", "MENU PRINCIPAL")], 230
        return [(key, label, (300, y0 + i * 84, 700, y0 + i * 84 + 62))
                for i, (key, label) in enumerate(items)]

    def press_menu_key(self, key):
        key = key.upper()
        if self.state == "menu":
            if key == "1":
                self.reset()
            elif key == "2":
                self.open_info("help")
            elif key == "3":
                self.open_info("know")
        elif self.state == "pause":
            if key == "P":
                self.state = "play"
            elif key == "I":
                self.open_info("help")
            elif key == "K":
                self.open_info("know")
            elif key == "M":
                self.state = "menu"

    def open_info(self, kind):
        """Abre 'help' (Instruções) ou 'know' (Conhecimento); ESC volta para a tela de origem."""
        if self.state not in ("help", "know"):
            self.back_state = self.state
        self.state = kind
        self.info_page = 0

    def close_info(self):
        self.state = self.back_state

    def info_pages(self):
        return KNOW_PAGES if self.state == "know" else HELP_PAGES

    def info_rows(self):
        """Linhas do índice lateral: ('head' | 'page', rótulo, índice da página, y)."""
        rows, y, last = [], 92, None
        for i, p in enumerate(self.info_pages()):
            if p["group"] != last:
                last = p["group"]
                rows.append(("head", GROUP_NAMES[last], None, y))
                y += 28
            rows.append(("page", p["short"], i, y))
            y += 24
        return rows

    def click_info(self, x, y):
        last = len(self.info_pages()) - 1
        for kind, _label, idx, ry in self.info_rows():
            if kind == "page" and 24 <= x <= 284 and ry - 12 <= y <= ry + 12:
                self.info_page = idx
                return
        if 616 <= y <= 646:
            if 324 <= x <= 454:
                self.info_page = max(0, self.info_page - 1)
            elif 826 <= x <= 956:
                self.info_page = min(last, self.info_page + 1)

    # -- barras de "H" ------------------------------------------------------
    def bar_cols(self):
        slot = (BAR_RIGHT - BAR_LEFT) / self.n
        return min(6, max(2, int(slot // CW) - 2))

    def bar_box(self, i):
        """Caixa (x1, y1, x2, y2) da barra i."""
        slot = (BAR_RIGHT - BAR_LEFT) / self.n
        cols = self.bar_cols()
        cx = BAR_LEFT + slot * (i + 0.5)
        w = cols * CW
        h = self.arr[i] * CH
        return cx - w / 2, BAR_BASE - h, cx + w / 2, BAR_BASE

    def bar_at(self, mx, my):
        if my < BAR_TOP or not (BAR_LEFT <= mx < BAR_RIGHT):
            return None
        return int((mx - BAR_LEFT) // ((BAR_RIGHT - BAR_LEFT) / self.n))

    def finish_level(self):
        used = self.swaps + self.hints
        self.last_eff = min(1.0, self.optimal / max(used, 1))
        self.last_bonus = int(1000 * self.last_eff ** 2) + self.level * 100
        self.score += self.last_bonus
        self.state = "level_done"

    def burst(self, x, y, color, n=18):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(60, 260)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s,
                                   random.uniform(0.3, 0.8), color])

    # -- atualização --------------------------------------------------------
    def update(self, dt):
        hit = (self.mx + 6, self.my + 10)

        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0]

        if self.state != "play":
            return

        self.t += dt
        self.inv = max(0, self.inv - dt)
        self.hit_cd = max(0, self.hit_cd - dt)
        self.shake = max(0, self.shake - dt)
        if self.hint_pair:
            self.hint_t -= dt
            if self.hint_t <= 0:
                self.hint_pair = None

        for e in self.enemies:
            e.update(dt, hit)
        for r in self.respawns[:]:
            r[0] -= dt
            if r[0] <= 0:
                self.enemies.append(Enemy(r[1], self.level, hit))
                self.respawns.remove(r)

        self.next_power -= dt
        if self.next_power <= 0 and len(self.powerups) < 2:
            self.powerups.append(PowerUp())
            self.next_power = random.uniform(8, 14)
        for p in self.powerups[:]:
            p.update(dt)
            if p.life <= 0:
                self.powerups.remove(p)
            elif math.hypot(p.x - hit[0], p.y - hit[1]) < p.r + HIT_R + 4:
                self.powerups.remove(p)
                self.inv = 6.0
                self.burst(p.x, p.y, "#ffe650", 30)

        for e in self.enemies[:]:
            if circle_hits_rect(hit[0], hit[1], HIT_R, e.x, e.y, e.hw, e.hh):
                if self.inv > 0:
                    self.enemies.remove(e)
                    self.respawns.append([random.uniform(2.5, 4.5), e.kind])
                    self.score += 50
                    self.burst(e.x, e.y, "#ffc850", 26)
                elif self.hit_cd <= 0:
                    self.lives -= 1
                    self.hit_cd = 1.5
                    self.shake = 0.3
                    self.burst(hit[0], hit[1], "#ff5050", 22)
                    dx, dy = e.x - hit[0], e.y - hit[1]
                    d = math.hypot(dx, dy) or 1
                    e.vx, e.vy = dx / d * 260, dy / d * 260
                    if self.lives <= 0:
                        self.state = "gameover"

    # -- desenho ------------------------------------------------------------
    def text(self, x, y, s, font, color="white", anchor="nw", width=None):
        kw = {"width": width} if width else {}
        self.c.create_text(x + 2, y + 2, text=s, font=font, fill="#000000", anchor=anchor, **kw)
        self.c.create_text(x, y, text=s, font=font, fill=color, anchor=anchor, **kw)

    def draw_cursor(self):
        c, x, y = self.c, self.mx, self.my
        px = 2
        if self.inv > 0:
            col = hsv(self.t * 2, 0.7, 1)
            R = 28
            c.create_rectangle(x + 6 - R, y + 10 - R, x + 6 + R, y + 10 + R, outline=col, width=2)
            fill = "#ffffff"
        elif self.hit_cd > 0 and int(self.t * 14) % 2 == 0:
            fill = "#ff5a5a"
        else:
            fill = "#ffffff"
        sprite(c, SPR_ARROW, x, y, px, "#0a0a0a", outline="#0a0a0a", flip_o=fill)
        if self.show_hitbox:
            c.create_oval(x + 6 - HIT_R, y + 10 - HIT_R, x + 6 + HIT_R, y + 10 + HIT_R,
                          outline="#00ff78")

    def draw_bars(self):
        c = self.c
        c.create_rectangle(BAR_LEFT - 12, BAR_TOP, BAR_RIGHT + 12, H, fill="#14172b", outline="#2a2f55", width=2)
        cols = self.bar_cols()
        for i in range(self.n):
            v = self.arr[i]
            x1, y1, x2, y2 = self.bar_box(i)
            cx = (x1 + x2) / 2
            if v == i + 1:
                col, top = "#4dff88", "#c8ffd8"
            else:
                col = hsv((v - 1) / max(self.n, 1) * 0.75, 0.65, 0.95)
                top = hsv((v - 1) / max(self.n, 1) * 0.75, 0.25, 1.0)
            row = "H" * cols
            for r in range(v):
                cy = BAR_BASE - (r + 0.5) * CH
                c.create_text(cx, cy, text=row, font=F_BAR, fill=top if r == v - 1 else col)
            c.create_text(cx, y1 - 10, text=str(v), font=F_SM, fill="#e8e8ff")
            if self.selected == i:
                c.create_rectangle(x1 - 4, y1 - 22, x2 + 4, y2 + 2, outline="white", width=3)
            if self.hint_pair and i in self.hint_pair:
                c.create_rectangle(x1 - 4, y1 - 22, x2 + 4, y2 + 2, outline="#ffdc3c", width=3)

    def draw_hearts(self, x, y):
        for k in range(self.lives):
            sprite(self.c, SPR_HEART, x + k * 28, y, 3, "#ff4d6a")

    def draw_hud(self):
        used = self.swaps + self.hints
        self.text(20, 12, f"FASE {self.level}", F_MED, "#ffffff")
        self.text(20, 42, f"PONTOS {self.score:05d}", F_MED, "#ffe678")
        self.draw_hearts(20, 76)
        self.text(W - 20, 12, f"TROCAS {used}  (MIN {self.optimal})", F_MED, "#96dcff", "ne")
        self.text(W - 20, 44, "Clique em 2 barras p/ trocar | H dica | P pausa | F1 hitbox", F_SM, "#7e84ad", "ne")
        if self.inv > 0:
            c = self.c
            c.create_rectangle(W // 2 - 100, 16, W // 2 + 100, 30, fill="#3c3c14", outline="")
            c.create_rectangle(W // 2 - 100, 16, W // 2 - 100 + 200 * self.inv / 6, 30,
                               fill="#ffd700", outline="")
            self.text(W // 2, 46, "INVULNERAVEL! MATE OS BUGS!", F_SM, "#fff096", "center")

    def draw_quiz(self):
        c, qz = self.c, self.quiz
        c.create_rectangle(0, 0, W, H, fill="#080914", outline="")
        c.create_rectangle(80, 60, W - 80, H - 60, outline="#4dd2ff", width=4)
        c.create_rectangle(92, 72, W - 92, H - 72, outline="#2a5f80", width=2)
        self.text(W // 2, 100, "== MINIGAME: COMPLEXIDADE ==", F_MED, "#4dd2ff", "center")
        self.text(W // 2, 190, qz["q"], F_MED, "#ffffff", "center", width=W - 240)
        chosen = qz["chosen"]
        for i, opt in enumerate(qz["opts"]):
            x1, y1, x2, y2 = self.quiz_option_rect(i)
            hover = chosen is None and x1 <= self.mx <= x2 and y1 <= self.my <= y2
            fill, edge, tcol = "#14172b", "#5a6199", "#ffffff"
            if hover:
                fill, edge = "#1f2450", "#ffe678"
            if chosen is not None:
                if i == qz["correct"]:
                    fill, edge, tcol = "#12351f", "#4dff88", "#c8ffd8"
                elif i == chosen:
                    fill, edge, tcol = "#3a1420", "#ff4d63", "#ffc0c8"
            c.create_rectangle(x1, y1, x2, y2, fill=fill, outline=edge, width=3)
            self.text(x1 + 24, (y1 + y2) // 2, f"[{i + 1}]  {opt}", F_MED, tcol, "w", width=x2 - x1 - 48)
        if chosen is not None:
            ok = chosen == qz["correct"]
            self.text(W // 2, 568, qz["msg"], F_MED, "#4dff88" if ok else "#ff6b81", "center")
            self.text(W // 2, 606, qz["expl"], F_SM, "#b4bedc", "center", width=W - 240)
            self.text(W // 2, 650, "ESPAÇO para a próxima fase", F_SM, "#ffe678", "center")
        else:
            self.text(W // 2, 600, "Clique numa opção ou aperte 1, 2 ou 3", F_SM, "#7e84ad", "center")

    def draw_grid(self):
        for i in range(0, W, 40):
            self.c.create_line(i, 0, i, H, fill=GRID)
        for j in range(0, H, 40):
            self.c.create_line(0, j, W, j, fill=GRID)

    def draw_buttons(self):
        for key, label, (x1, y1, x2, y2) in self.menu_buttons():
            hover = x1 <= self.mx <= x2 and y1 <= self.my <= y2
            self.c.create_rectangle(x1, y1, x2, y2, fill="#1f2450" if hover else "#14172b",
                                    outline="#ffe678" if hover else "#5a6199", width=3)
            self.text((x1 + x2) // 2, (y1 + y2) // 2, f"[{key}]  {label}", F_MED, "#ffffff", "center")

    def draw_menu(self):
        c = self.c
        self.draw_grid()
        self.text(W // 2, 110, "CAÇA-BUGS", F_BIG, "#4dff88", "center")
        self.text(W // 2, 168, "ORDENAÇÃO EFICIENTE", F_MED, "#ffe678", "center")
        frame = int(time.perf_counter() * 6) % 2
        for x, col in ((190, "#ff4d63"), (810, "#b46cff")):
            c.create_text(x + 2, 232, text=ENEMY_TEXTS[frame], font=F_ENEMY, fill="#000000")
            c.create_text(x, 230, text=ENEMY_TEXTS[frame], font=F_ENEMY, fill=col)
        self.draw_buttons()
        self.text(W // 2, 620, "Dica: leia o CONHECIMENTO antes de jogar para ir bem no quiz.",
                  F_SM, "#7e84ad", "center")
        self.text(W // 2, 650, "Atalhos: 1, 2, 3 ou clique | ESC fecha o jogo", F_SM, "#7e84ad", "center")

    def draw_info(self):
        c = self.c
        know = self.state == "know"
        pages = self.info_pages()
        page = pages[self.info_page]
        self.text(24, 18, "CONHECIMENTO" if know else "INSTRUÇÕES", F_MED, "#4dd2ff")
        self.text(W - 24, 22, "setas: navegar | I: instruções | K: conhecimento | ESC: voltar",
                  F_SM, "#7e84ad", "ne")
        c.create_rectangle(24, 64, 284, 660, fill="#14172b", outline="#2a2f55", width=2)
        c.create_rectangle(304, 64, 976, 660, fill="#0f1124", outline="#2a2f55", width=2)

        # índice lateral
        for kind, label, idx, y in self.info_rows():
            if kind == "head":
                c.create_text(34, y, text=label, font=F_SM, fill="#4dd2ff", anchor="w")
                continue
            cur = idx == self.info_page
            if cur:
                c.create_rectangle(30, y - 12, 278, y + 12, fill="#1f2450", outline="#ffe678")
            c.create_rectangle(38, y - 4, 46, y + 4, fill=LEVEL_COLORS[pages[idx]["level"]], outline="")
            c.create_text(54, y, text=label, font=F_SM, fill="#ffffff" if cur else "#b4bedc", anchor="w")
        if know:  # legenda das cores de nível
            for x, lvl, name in ((34, "basic", "básico"), (112, "mid", "interm."), (199, "adv", "avanç.")):
                c.create_rectangle(x, 632, x + 8, 640, fill=LEVEL_COLORS[lvl], outline="")
                c.create_text(x + 14, 636, text=name, font=F_SM, fill="#7e84ad", anchor="w")

        # página
        x0 = 324
        c.create_text(x0, 84, text=page["title"], font=F_MED, fill="#ffffff", anchor="nw")
        c.create_text(x0, 114, text=LEVEL_TAGS[page["level"]], font=F_SM,
                      fill=LEVEL_COLORS[page["level"]], anchor="nw")
        y = 142
        for row in page_rows(page):
            if row is None:
                y += 10
                continue
            c.create_text(x0, y, text=row, font=F_SM, fill="#d8dcf5", anchor="nw")
            y += TXT_LH
        if page.get("box"):
            title, lines = page["box"]
            y += 18
            h = 30 + len(lines) * TXT_LH + 14
            c.create_rectangle(x0, y, x0 + 632, y + h, fill="#0b0c16", outline="#4dd2ff", width=2)
            c.create_text(x0 + 12, y + 8, text=title, font=F_SM, fill="#4dd2ff", anchor="nw")
            yy = y + 34
            for ln in lines:
                c.create_text(x0 + 12, yy, text=ln, font=F_SM, fill="#ffe678", anchor="nw")
                yy += TXT_LH
        if page.get("ref"):
            c.create_text(x0, 590, text=page["ref"], font=F_SM, fill="#7e84ad", anchor="nw")

        # navegação
        last = len(pages) - 1
        for show, (x1, x2), label in ((self.info_page > 0, (324, 454), "< Anterior"),
                                      (self.info_page < last, (826, 956), "Próxima >")):
            if not show:
                continue
            hover = x1 <= self.mx <= x2 and 616 <= self.my <= 646
            c.create_rectangle(x1, 616, x2, 646, fill="#1f2450" if hover else "#14172b",
                               outline="#ffe678" if hover else "#5a6199", width=2)
            c.create_text((x1 + x2) // 2, 631, text=label, font=F_SM, fill="#ffffff")
        c.create_text(640, 631, text=f"{self.info_page + 1}/{len(pages)}", font=F_SM, fill="#b4bedc")

    def draw(self):
        c = self.c
        c.delete("all")
        ox = oy = 0
        if self.shake > 0:
            ox, oy = random.randint(-6, 6), random.randint(-6, 6)

        if self.state == "quiz":
            self.draw_quiz()
            self.draw_cursor()
            return
        if self.state == "menu":
            self.draw_menu()
            self.draw_cursor()
            return
        if self.state in ("help", "know"):
            self.draw_info()
            self.draw_cursor()
            return

        self.draw_grid()

        self.draw_bars()
        for p in self.powerups:
            p.draw(c, self.t)
        for e in self.enemies:
            e.draw(c, self.show_hitbox)
        for p in self.particles:
            r = max(2, int(p[4] * 7))
            c.create_rectangle(p[0] - r, p[1] - r, p[0] + r, p[1] + r, fill=p[5], outline="")
        self.draw_hud()

        if self.state == "level_done":
            c.create_rectangle(0, 0, W, H, fill="black", stipple="gray50", outline="")
            self.text(W // 2, 200, "ORDENADO!", F_BIG, "#78ffa0", "center")
            used = self.swaps + self.hints
            self.text(W // 2, 275, f"Trocas: {used}  |  Minimo: {self.optimal}", F_MED, "white", "center")
            self.text(W // 2, 315, f"Eficiencia: {int(self.last_eff * 100)}%   Bonus: +{self.last_bonus}",
                      F_MED, "#ffe678", "center")
            msg = "PERFEITO! Algoritmo otimo!" if self.last_eff >= 0.999 else "Da pra fazer com menos trocas..."
            self.text(W // 2, 355, msg, F_SM, "#b4bedc", "center")
            self.text(W // 2, 410, "ESPAÇO -> minigame de complexidade", F_MED, "white", "center")
            self.text(W // 2, 455, "K: estudar no Conhecimento antes do quiz", F_SM, "#4dd2ff", "center")
        elif self.state == "gameover":
            c.create_rectangle(0, 0, W, H, fill="black", stipple="gray75", outline="")
            self.text(W // 2, 250, "GAME OVER", F_BIG, "#ff5a6e", "center")
            self.text(W // 2, 320, f"Pontuacao final: {self.score}  (fase {self.level})",
                      F_MED, "white", "center")
            self.text(W // 2, 365, "Pressione R para reiniciar", F_MED, "white", "center")
            self.text(W // 2, 410, "M: menu principal  |  K: Conhecimento", F_SM, "#4dd2ff", "center")
        elif self.state == "pause":
            c.create_rectangle(0, 0, W, H, fill="black", stipple="gray50", outline="")
            self.text(W // 2, 140, "PAUSADO", F_BIG, "#ffe678", "center")
            self.draw_buttons()

        self.draw_cursor()
        if ox or oy:
            c.move("all", ox, oy)

    # -- loop ---------------------------------------------------------------
    def tick(self):
        now = time.perf_counter()
        dt = min(now - self.last, 0.05)
        self.last = now
        self.update(dt)
        self.draw()
        self.root.after(max(1, int(1000 / FPS)), self.tick)


if __name__ == "__main__":
    g = Game()
    g.root.mainloop()