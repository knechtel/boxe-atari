"""
Boxe Retrô - jogo de boxe com visão de cima, inspirado nos jogos de boxe
dos consoles 8-bit dos anos 80.

Regras:
  * Cada soco que acerta a cabeça do adversário vale 1 ponto
    (2 pontos se for um soco curto, de perto).
  * Quem chegar a 100 pontos vence por nocaute.
  * Se o tempo (2 minutos) acabar, vence quem tiver mais pontos.

Controles:
  Jogador 1 (vermelho): W A S D para mover, ESPAÇO para socar
  Jogador 2 (azul):     setas para mover, ENTER para socar
  P = pausa   ESC = volta ao menu
"""

import array
import math
import random
import sys

import pygame

# ---------------------------------------------------------------- config
LARGURA, ALTURA = 800, 600
FPS = 60
TEMPO_ROUND = 120          # segundos
PONTOS_KO = 100

RINGUE = pygame.Rect(90, 110, LARGURA - 180, ALTURA - 170)

COR_FUNDO = (24, 26, 34)
COR_LONA = (70, 132, 92)
COR_LONA_ESCURA = (60, 118, 80)
COR_CORDA = (235, 235, 235)
COR_POSTE = (200, 200, 210)
COR_TEXTO = (240, 240, 240)
COR_PELE = (226, 176, 132)
COR_CABELO = (40, 30, 25)

RAIO_CABECA = 17
RAIO_LUVA = 10
RAIO_CORPO = 30            # usado para colisão entre os lutadores
OMBRO_Y = 24               # distância vertical do ombro ao centro
OMBRO_X = 6
ALCANCE = 46               # quanto o braço estica no soco
VELOCIDADE = 3.2

FRAMES_IDA = 6             # frames para esticar o braço
FRAMES_VOLTA = 9           # frames para recolher
FRAMES_ATORDOADO = 14
EMPURRAO = 22


# ---------------------------------------------------------------- som
def criar_som(freq, duracao, volume=0.35, ruido=False):
    """Gera um som simples (onda quadrada ou ruído) sem precisar de numpy."""
    taxa = 22050
    n = int(taxa * duracao)
    dados = array.array("h")
    amp = int(32767 * volume)
    for i in range(n):
        env = 1.0 - i / n                      # decaimento linear
        if ruido:
            v = random.uniform(-1, 1)
        else:
            v = 1 if math.sin(2 * math.pi * freq * i / taxa) >= 0 else -1
        dados.append(int(v * amp * env))
    return pygame.mixer.Sound(buffer=dados.tobytes())


class Sons:
    def __init__(self):
        self.ok = False
        try:
            pygame.mixer.init(22050, -16, 1, 512)
            self.soco = criar_som(0, 0.06, 0.25, ruido=True)
            self.acerto = criar_som(110, 0.12, 0.35)
            self.forte = criar_som(70, 0.18, 0.4)
            self.sino = criar_som(880, 0.6, 0.25)
            self.ok = True
        except Exception:
            pass

    def tocar(self, nome):
        if self.ok:
            getattr(self, nome).play()


# ---------------------------------------------------------------- lutador
class Lutador:
    def __init__(self, x, y, cor, cor_luva, nome):
        self.x, self.y = float(x), float(y)
        self.inicio = (x, y)
        self.cor = cor
        self.cor_luva = cor_luva
        self.nome = nome
        self.pontos = 0
        self.direcao = 1          # 1 = olhando para a direita, -1 = esquerda
        self.soco_frame = 0       # 0 = sem soco
        self.braco = 0            # -1 = braço de cima, 1 = braço de baixo
        self.acertou = False
        self.atordoado = 0
        self.vx = 0.0             # empurrão recebido
        self.vy = 0.0
        self.flash = 0

    def resetar(self):
        self.x, self.y = map(float, self.inicio)
        self.pontos = 0
        self.soco_frame = 0
        self.atordoado = 0
        self.vx = self.vy = 0

    # ---- estado do soco
    @property
    def socando(self):
        return self.soco_frame > 0

    def extensao(self):
        """0..1 - quanto o braço está esticado agora."""
        f = self.soco_frame
        if f == 0:
            return 0.0
        if f <= FRAMES_IDA:
            return f / FRAMES_IDA
        return 1.0 - (f - FRAMES_IDA) / FRAMES_VOLTA

    def ombro(self, braco):
        return (self.x + self.direcao * OMBRO_X, self.y + braco * OMBRO_Y)

    def pos_luva(self, braco):
        ox, oy = self.ombro(braco)
        ext = self.extensao() if (self.socando and braco == self.braco) else 0
        # em repouso a luva fica um pouco à frente do ombro, em guarda
        alcance = 14 + ALCANCE * ext
        # o soco converge levemente para a linha da cabeça
        puxada = -braco * 10 * ext
        return (ox + self.direcao * alcance, oy + puxada)

    def socar(self, alvo):
        if self.socando or self.atordoado:
            return False
        # usa o braço do lado em que o adversário está
        self.braco = -1 if alvo.y < self.y else 1
        self.soco_frame = 1
        self.acertou = False
        return True

    # ---- atualização
    def mover(self, dx, dy):
        if self.atordoado:
            return
        fator = 0.55 if self.socando else 1.0
        if dx and dy:
            fator *= 0.7071
        self.x += dx * VELOCIDADE * fator
        self.y += dy * VELOCIDADE * fator

    def atualizar(self, outro):
        self.direcao = 1 if outro.x >= self.x else -1
        if self.socando:
            self.soco_frame += 1
            if self.soco_frame > FRAMES_IDA + FRAMES_VOLTA:
                self.soco_frame = 0
        if self.atordoado:
            self.atordoado -= 1
        if self.flash:
            self.flash -= 1
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.75
        self.vy *= 0.75
        margem = RAIO_CORPO
        self.x = max(RINGUE.left + margem, min(RINGUE.right - margem, self.x))
        self.y = max(RINGUE.top + margem, min(RINGUE.bottom - margem, self.y))

    # ---- desenho
    def desenhar(self, tela):
        cx, cy = int(self.x), int(self.y)
        d = self.direcao

        # sombra
        sombra = pygame.Surface((80, 80), pygame.SRCALPHA)
        pygame.draw.ellipse(sombra, (0, 0, 0, 70), (10, 18, 60, 50))
        tela.blit(sombra, (cx - 40 + 4, cy - 40 + 4))

        # braços (de trás para frente)
        for braco in (-1, 1):
            ox, oy = self.ombro(braco)
            lx, ly = self.pos_luva(braco)
            pygame.draw.line(tela, COR_PELE, (ox, oy), (lx, ly), 9)

        # tronco / ombros (vistos de cima)
        corpo = pygame.Rect(0, 0, 30, 2 * OMBRO_Y + 14)
        corpo.center = (cx - d * 3, cy)
        pygame.draw.ellipse(tela, COR_PELE, corpo)
        # regata colorida
        regata = corpo.inflate(-8, -14)
        pygame.draw.ellipse(tela, self.cor, regata)

        # cabeça
        cor_cabeca = (255, 255, 255) if self.flash % 4 >= 2 else COR_PELE
        pygame.draw.circle(tela, cor_cabeca, (cx, cy), RAIO_CABECA)
        pygame.draw.circle(tela, COR_CABELO, (cx - d * 4, cy), RAIO_CABECA - 4)
        pygame.draw.circle(tela, cor_cabeca, (cx + d * 6, cy), 7)  # rosto/nariz

        # luvas
        for braco in (-1, 1):
            lx, ly = self.pos_luva(braco)
            pygame.draw.circle(tela, self.cor_luva, (int(lx), int(ly)), RAIO_LUVA)
            pygame.draw.circle(tela, (255, 255, 255), (int(lx) - 3, int(ly) - 3), 3)

        if self.atordoado:
            t = pygame.time.get_ticks() / 120
            for i in range(3):
                a = t + i * 2.094
                sx = cx + math.cos(a) * 22
                sy = cy - 4 + math.sin(a) * 8
                pygame.draw.circle(tela, (255, 230, 80), (int(sx), int(sy)), 3)


# ---------------------------------------------------------------- IA
class IA:
    def __init__(self, lutador, nivel=1):
        self.l = lutador
        self.nivel = nivel  # 0 fácil, 1 normal, 2 difícil
        self.recarga = 0
        self.desvio_y = 0
        self.troca = 0

    def atualizar(self, alvo):
        l = self.l
        reacao = (0.08, 0.16, 0.30)[self.nivel]
        agressao = (0.05, 0.10, 0.20)[self.nivel]

        self.troca -= 1
        if self.troca <= 0:
            self.troca = random.randint(30, 90)
            self.desvio_y = random.choice((-1, 1)) * random.randint(0, 22)

        dist_x = alvo.x - l.x
        dist_y = (alvo.y + self.desvio_y) - l.y
        distancia_ideal = 62 + random.randint(-4, 4)

        dx = dy = 0
        # se o adversário está socando, às vezes recua/desvia
        if alvo.socando and alvo.extensao() < 0.6 and random.random() < reacao:
            dy = -1 if (alvo.y + alvo.braco * OMBRO_Y) > l.y else 1
            dx = -1 if dist_x > 0 else 1
        else:
            if abs(dist_x) > distancia_ideal + 6:
                dx = 1 if dist_x > 0 else -1
            elif abs(dist_x) < distancia_ideal - 10:
                dx = -1 if dist_x > 0 else 1
            if abs(dist_y) > 6:
                dy = 1 if dist_y > 0 else -1

        l.mover(dx, dy)

        if self.recarga > 0:
            self.recarga -= 1
        alcance_ok = abs(alvo.x - l.x) < 95 and abs(alvo.y - l.y) < 40
        if alcance_ok and self.recarga == 0 and random.random() < agressao + 0.1:
            if l.socar(alvo):
                self.recarga = (28, 18, 10)[self.nivel] + random.randint(0, 12)
                return True
        return False


# ---------------------------------------------------------------- jogo
class Jogo:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Boxe Retrô")
        self.tela = pygame.display.set_mode((LARGURA, ALTURA))
        self.relogio = pygame.time.Clock()
        self.fonte_grande = pygame.font.SysFont("monospace", 64, bold=True)
        self.fonte_placar = pygame.font.SysFont("monospace", 48, bold=True)
        self.fonte = pygame.font.SysFont("monospace", 22, bold=True)
        self.fonte_peq = pygame.font.SysFont("monospace", 16)
        self.sons = Sons()

        cy = RINGUE.centery
        self.p1 = Lutador(RINGUE.left + 110, cy, (210, 50, 50), (170, 20, 20), "VERMELHO")
        self.p2 = Lutador(RINGUE.right - 110, cy, (50, 90, 220), (25, 50, 170), "AZUL")
        self.dois_jogadores = False
        self.nivel = 1
        self.ia = IA(self.p2, self.nivel)
        self.estado = "menu"
        self.tempo = TEMPO_ROUND * FPS
        self.vencedor = None
        self.pausado = False
        self.mensagem = ""
        self.msg_timer = 0
        self.tremor = 0

    # ---- controle de partida
    def nova_luta(self):
        self.p1.resetar()
        self.p2.resetar()
        self.ia = IA(self.p2, self.nivel)
        self.tempo = TEMPO_ROUND * FPS
        self.vencedor = None
        self.pausado = False
        self.estado = "luta"
        self.sons.tocar("sino")

    def terminar(self, motivo):
        self.estado = "fim"
        self.sons.tocar("sino")
        if self.p1.pontos > self.p2.pontos:
            self.vencedor = self.p1
        elif self.p2.pontos > self.p1.pontos:
            self.vencedor = self.p2
        else:
            self.vencedor = None
        self.mensagem = motivo

    # ---- lógica
    def checar_soco(self, atacante, defensor):
        if not atacante.socando or atacante.acertou:
            return
        if atacante.soco_frame > FRAMES_IDA + 2:   # só na ida do braço
            return
        lx, ly = atacante.pos_luva(atacante.braco)
        if math.hypot(lx - defensor.x, ly - defensor.y) <= RAIO_CABECA + RAIO_LUVA:
            atacante.acertou = True
            perto = abs(atacante.x - defensor.x) < 58
            pontos = 2 if perto else 1
            atacante.pontos = min(PONTOS_KO, atacante.pontos + pontos)
            defensor.atordoado = FRAMES_ATORDOADO
            defensor.flash = 12
            defensor.soco_frame = 0
            defensor.vx = atacante.direcao * EMPURRAO * 0.3
            defensor.vy = -atacante.braco * 2.5
            self.tremor = 6 if perto else 3
            self.sons.tocar("forte" if perto else "acerto")
            if atacante.pontos >= PONTOS_KO:
                self.terminar("NOCAUTE!")

    def separar(self):
        a, b = self.p1, self.p2
        dx, dy = b.x - a.x, b.y - a.y
        dist = math.hypot(dx, dy)
        minimo = RAIO_CORPO * 1.6
        if dist < minimo:
            if dist == 0:
                dx, dist = 1, 1
            empurra = (minimo - dist) / 2
            nx, ny = dx / dist, dy / dist
            a.x -= nx * empurra
            a.y -= ny * empurra
            b.x += nx * empurra
            b.y += ny * empurra

    def atualizar_luta(self):
        teclas = pygame.key.get_pressed()
        dx = (teclas[pygame.K_d] - teclas[pygame.K_a])
        dy = (teclas[pygame.K_s] - teclas[pygame.K_w])
        self.p1.mover(dx, dy)

        if self.dois_jogadores:
            dx = (teclas[pygame.K_RIGHT] - teclas[pygame.K_LEFT])
            dy = (teclas[pygame.K_DOWN] - teclas[pygame.K_UP])
            self.p2.mover(dx, dy)
        else:
            if self.ia.atualizar(self.p1):
                self.sons.tocar("soco")

        self.p1.atualizar(self.p2)
        self.p2.atualizar(self.p1)
        self.separar()
        self.checar_soco(self.p1, self.p2)
        if self.estado == "luta":
            self.checar_soco(self.p2, self.p1)

        if self.estado == "luta":
            self.tempo -= 1
            if self.tempo <= 0:
                self.tempo = 0
                self.terminar("FIM DO TEMPO")

    # ---- desenho
    def desenhar_ringue(self):
        t = self.tela
        t.fill(COR_FUNDO)
        # avental do ringue
        pygame.draw.rect(t, (50, 50, 60), RINGUE.inflate(40, 40), border_radius=6)
        # lona listrada
        pygame.draw.rect(t, COR_LONA, RINGUE)
        for i in range(0, RINGUE.width, 40):
            if (i // 40) % 2:
                faixa = pygame.Rect(RINGUE.left + i, RINGUE.top, 40, RINGUE.height)
                pygame.draw.rect(t, COR_LONA_ESCURA, faixa.clip(RINGUE))
        # cordas
        for k, inf in enumerate((0, 8, 16)):
            r = RINGUE.inflate(inf, inf)
            pygame.draw.rect(t, COR_CORDA if k != 1 else (200, 60, 60), r, 2)
        # postes
        for px, py in (RINGUE.topleft, RINGUE.topright,
                       RINGUE.bottomleft, RINGUE.bottomright):
            pygame.draw.circle(t, COR_POSTE, (px, py), 12)
            pygame.draw.circle(t, (120, 120, 130), (px, py), 12, 2)

    def texto(self, txt, fonte, cor, centro):
        img = fonte.render(txt, True, cor)
        self.tela.blit(img, img.get_rect(center=centro))

    def desenhar_placar(self):
        self.texto(f"{self.p1.pontos:3d}", self.fonte_placar, self.p1.cor, (150, 48))
        self.texto(f"{self.p2.pontos:3d}", self.fonte_placar, self.p2.cor, (LARGURA - 150, 48))
        seg = math.ceil(self.tempo / FPS)
        cor = (255, 90, 90) if seg <= 10 and self.estado == "luta" else COR_TEXTO
        self.texto(f"{seg // 60}:{seg % 60:02d}", self.fonte_placar, cor, (LARGURA // 2, 48))
        nome2 = self.p2.nome if self.dois_jogadores else f"CPU ({['FÁCIL','NORMAL','DIFÍCIL'][self.nivel]})"
        self.texto(self.p1.nome, self.fonte_peq, self.p1.cor, (150, 86))
        self.texto(nome2, self.fonte_peq, self.p2.cor, (LARGURA - 150, 86))
        # barras até o nocaute
        for p, x0 in ((self.p1, 60), (self.p2, LARGURA - 240)):
            pygame.draw.rect(self.tela, (60, 60, 70), (x0, 96, 180, 6))
            pygame.draw.rect(self.tela, p.cor, (x0, 96, int(180 * p.pontos / PONTOS_KO), 6))

    def desenhar_cena(self):
        self.desenhar_ringue()
        # o lutador mais "abaixo" é desenhado por último
        for p in sorted((self.p1, self.p2), key=lambda q: q.y):
            p.desenhar(self.tela)
        self.desenhar_placar()

    def desenhar_menu(self):
        self.desenhar_ringue()
        self.p1.desenhar(self.tela)
        self.p2.desenhar(self.tela)
        veu = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        veu.fill((0, 0, 0, 160))
        self.tela.blit(veu, (0, 0))
        self.texto("BOXE RETRÔ", self.fonte_grande, (255, 210, 70), (LARGURA // 2, 120))
        niveis = ["FÁCIL", "NORMAL", "DIFÍCIL"]
        linhas = [
            "1 - Jogador vs CPU",
            "2 - Dois jogadores",
            f"D - Dificuldade da CPU: {niveis[self.nivel]}",
            "",
            "Jogador 1: W A S D + ESPAÇO",
            "Jogador 2: SETAS + ENTER",
            "P pausa  |  ESC menu/sair",
        ]
        for i, l in enumerate(linhas):
            self.texto(l, self.fonte, COR_TEXTO, (LARGURA // 2, 230 + i * 36))
        self.texto(f"Acerto = 1 ponto, de perto = 2.  {PONTOS_KO} pontos = nocaute.",
                   self.fonte_peq, (200, 200, 200), (LARGURA // 2, 520))

    def desenhar_fim(self):
        veu = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        veu.fill((0, 0, 0, 140))
        self.tela.blit(veu, (0, 0))
        self.texto(self.mensagem, self.fonte_grande, (255, 210, 70), (LARGURA // 2, 230))
        if self.vencedor:
            nome = self.vencedor.nome
            if self.vencedor is self.p2 and not self.dois_jogadores:
                nome = "CPU"
            self.texto(f"{nome} VENCEU!", self.fonte_placar, self.vencedor.cor, (LARGURA // 2, 310))
        else:
            self.texto("EMPATE!", self.fonte_placar, COR_TEXTO, (LARGURA // 2, 310))
        self.texto("ENTER para lutar de novo  |  ESC para o menu",
                   self.fonte, COR_TEXTO, (LARGURA // 2, 390))

    # ---- laço principal
    def eventos(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type != pygame.KEYDOWN:
                continue
            k = ev.key
            if self.estado == "menu":
                if k == pygame.K_1:
                    self.dois_jogadores = False
                    self.nova_luta()
                elif k == pygame.K_2:
                    self.dois_jogadores = True
                    self.nova_luta()
                elif k == pygame.K_d:
                    self.nivel = (self.nivel + 1) % 3
                elif k == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
            elif self.estado == "luta":
                if k == pygame.K_ESCAPE:
                    self.estado = "menu"
                elif k == pygame.K_p:
                    self.pausado = not self.pausado
                elif self.pausado:
                    pass
                elif k in (pygame.K_SPACE, pygame.K_f):
                    if self.p1.socar(self.p2):
                        self.sons.tocar("soco")
                elif self.dois_jogadores and k in (pygame.K_RETURN, pygame.K_KP_ENTER,
                                                   pygame.K_RCTRL):
                    if self.p2.socar(self.p1):
                        self.sons.tocar("soco")
            elif self.estado == "fim":
                if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    self.nova_luta()
                elif k == pygame.K_ESCAPE:
                    self.estado = "menu"

    def rodar(self):
        while True:
            self.eventos()
            if self.estado == "menu":
                self.desenhar_menu()
            else:
                if self.estado == "luta" and not self.pausado:
                    self.atualizar_luta()
                self.desenhar_cena()
                if self.tremor:
                    self.tremor -= 1
                    copia = self.tela.copy()
                    self.tela.fill(COR_FUNDO)
                    self.tela.blit(copia, (random.randint(-3, 3), random.randint(-3, 3)))
                if self.pausado:
                    self.texto("PAUSA", self.fonte_grande, (255, 210, 70),
                               (LARGURA // 2, ALTURA // 2))
                if self.estado == "fim":
                    self.desenhar_fim()
            pygame.display.flip()
            self.relogio.tick(FPS)


if __name__ == "__main__":
    Jogo().rodar()
