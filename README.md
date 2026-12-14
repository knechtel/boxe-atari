# Boxe Retrô

Jogo de boxe com visão de cima, feito em Python com pygame e inspirado nos jogos de boxe dos consoles 8-bit dos anos 80. Dá para jogar contra a CPU ou com dois jogadores no mesmo teclado.

## Requisitos

- Python 3.9 ou mais recente
- [pygame-ce](https://pyga.me/) (listado em `requirements.txt`)

> Este projeto usa o `pygame-ce` em vez do `pygame` comum. Em versões novas do Python, o `pygame` pode vir sem o módulo de som. Os comandos dos dois são os mesmos, então não é preciso mudar nada no código.

## Instalação

```bash
git clone <url-do-repositorio> box-atari
cd box-atari

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Como jogar

```bash
python boxe.py
```

Sem ativar o ambiente virtual:

```bash
.venv/bin/python boxe.py
```

### Menu

| Tecla | Ação |
|-------|------|
| `1` | Jogador vs CPU |
| `2` | Dois jogadores |
| `D` | Muda a dificuldade da CPU (fácil, normal ou difícil) |
| `ESC` | Sai do jogo |

### Durante a luta

| Ação | Jogador 1 (vermelho) | Jogador 2 (azul) |
|------|----------------------|------------------|
| Mover | `W` `A` `S` `D` | Setas |
| Socar | `ESPAÇO` (ou `F`) | `ENTER` (ou `Ctrl` direito) |

| Tecla | Ação |
|-------|------|
| `P` | Pausa e continua |
| `ESC` | Volta ao menu |
| `ENTER` | Começa outra luta (na tela final) |

## Regras

- Cada soco que acerta a cabeça do adversário vale **1 ponto**.
- Um soco curto, dado de perto, vale **2 pontos**.
- Quem chegar a **100 pontos** vence por **nocaute**.
- O round dura **2 minutos**. Se o tempo acabar, vence quem tiver mais pontos, e com pontos iguais a luta termina empatada.
- O soco sai pelo braço do lado em que o adversário está (de cima ou de baixo).
- Quem leva um golpe fica atordoado por um instante e é empurrado para trás.
- O lutador anda mais devagar enquanto soca.

## Dicas

- Para socar, alinhe-se na vertical com o adversário. Para se esquivar, saia dessa linha.
- Chegar perto rende mais pontos, mas deixa você mais exposto.
- No nível difícil, a CPU soca mais vezes e desvia com mais frequência.

## Configuração

As constantes no topo de `boxe.py` controlam o jogo. As principais são:

| Constante | Padrão | O que faz |
|-----------|--------|-----------|
| `TEMPO_ROUND` | `120` | Duração do round, em segundos |
| `PONTOS_KO` | `100` | Pontos necessários para o nocaute |
| `VELOCIDADE` | `3.2` | Velocidade dos lutadores |
| `ALCANCE` | `46` | Até onde o braço estica no soco |
| `FRAMES_ATORDOADO` | `14` | Quanto tempo o lutador fica atordoado após levar um golpe |

## Estrutura

```
box-atari/
├── boxe.py            # o jogo inteiro (lutador, IA, regras e telas)
├── requirements.txt   # dependências
└── README.md
```

Os efeitos sonoros são gerados pelo próprio código, então o jogo não usa arquivos de imagem nem de áudio.
