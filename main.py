# -*- coding: utf-8 -*-
import random
import math
from pygame import Rect  # Unica excecao permitida: usar Rect do pygame (para areas e territorios)

# ------------------------------------------------------------
# Configuracao basica (PgZero le WIDTH/HEIGHT/TITLE deste arquivo)
# ------------------------------------------------------------

WIDTH = 800
HEIGHT = 600
TITLE = "Mini Top-Down Roguelike"

# Tamanho do tile (em pixels) para o mapa em grade.
TILE = 32

# Dimensoes do mapa em celulas (grid), derivadas do tamanho da tela e do TILE.
GRID_W = WIDTH // TILE
GRID_H = HEIGHT // TILE

# FPS nominal usado para parametrizar tempo de troca de frames (step em frames convertido para segundos)
FPS = 60

# ------------------------------------------------------------
# Movimentacao e ajuste de animacao
# ------------------------------------------------------------

# Velocidades em pixels/segundo (usadas com dt: deslocamento = velocidade * dt)
PLAYER_SPEED = 150.0
ENEMY_SPEED = 90.0
BULLET_SPEED = 420.0

# Deslocamento inicial do projetil a partir do centro do player,  evita nascer dentro do player
BULLET_OFFSET = 12

# Passos de animacao (em frames) para idle e movimento.
# O codigo converte para tempo em segundos: step_time = ANIM_*_STEP / FPS.
ANIM_IDLE_STEP = 10
ANIM_MOVE_STEP = 6

# Limite de projeteis simultaneos
MAX_BULLETS = 6

# Regras simples de vitoria e reposicao de inimigos
TARGET_SCORE = 10
MIN_ENEMIES = 4

# ------------------------------------------------------------
# Game states (controle de telas e fluxo)
# ------------------------------------------------------------
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_GAMEOVER = "gameover"
STATE_WIN = "win"

# ------------------------------------------------------------
# Asset names (PgZero usa nomes sem extensao)
# ------------------------------------------------------------
SFX_SHOOT = "shoot"
SFX_HIT = "damage"
SFX_MENU = "menu_select"
BGM_NAME = "bg"

# Frames do heroi (idle e movimento)
HERO_IDLE = ["hero_idle_0", "hero_idle_1", "hero_idle_2", "hero_idle_3"]
HERO_MOVE = ["hero_walk_0", "hero_walk_1", "hero_walk_2", "hero_walk_3"]

# Frames do inimigo A (idle e movimento)
ENEMY_A_IDLE = ["enemy_a_idle_0", "enemy_a_idle_1", "enemy_a_idle_2", "enemy_a_idle_3"]
ENEMY_A_MOVE = ["enemy_a_walk_0", "enemy_a_walk_1", "enemy_a_walk_2", "enemy_a_walk_3"]

# Frames do inimigo B (idle e movimento)
ENEMY_B_IDLE = ["enemy_b_idle_0", "enemy_b_idle_1", "enemy_b_idle_2", "enemy_b_idle_3"]
ENEMY_B_MOVE = ["enemy_b_walk_0", "enemy_b_walk_1", "enemy_b_walk_2", "enemy_b_walk_3"]

# ------------------------------------------------------------
# Dados Globais do jogo (estado global explicito)
# ------------------------------------------------------------

game_state = STATE_MENU

# Toggles de audio
music_enabled = True
sfx_enabled = True

# Entidades do jogo (instanciadas em reset_game)
player = None
enemies = []
bullets = []
score = 0

# Conjunto de celulas bloqueadas (paredes/obstaculos), representadas por tuplas (cx, cy)
blocked_cells = set()

# ------------------------------------------------------------
# Territorios de patrulha dos inimigos (Rect interpretado em coordenadas de grade)
# ------------------------------------------------------------

# OBS:
# - Aqui Rect e usado como (left, top, width, height) em CELULAS (grid),
#   nao em pixels, para sorteio de alvos dentro de um territorio.
ENEMY_TERRITORIES = [
    Rect(2, 1, 8, 6),
    Rect(15, 2, 7, 7),
    Rect(2, 10, 8, 6),
    Rect(15, 10, 7, 6),
]

# ------------------------------------------------------------
# Retangulos dos botoes do menu (areas clicaveis em pixels)
# ------------------------------------------------------------

BUTTON_W = 260
BUTTON_H = 52

# Rects para UI: (x_px, y_px, w_px, h_px)
btn_start = Rect((WIDTH - BUTTON_W) // 2, 220, BUTTON_W, BUTTON_H)
btn_sound = Rect((WIDTH - BUTTON_W) // 2, 290, BUTTON_W, BUTTON_H)
btn_exit = Rect((WIDTH - BUTTON_W) // 2, 360, BUTTON_W, BUTTON_H)

# ------------------------------------------------------------
# Pequenos helpers
# ------------------------------------------------------------

def cell_center(cx, cy):
    """Retorna o centro (em pixels) da celula (cx, cy)."""
    # Converte coordenadas de grade para posicao em pixels (centro do tile)
    return (cx * TILE + TILE // 2, cy * TILE + TILE // 2)


def is_blocked(cell):
    """Retorna True se a celula (cx, cy) estiver bloqueada."""
    return cell in blocked_cells


def play_sfx(name):
    """Toca um efeito sonoro apenas se SFX estiver habilitado."""
    # PgZero expoe 'sounds' como catalogo de efeitos:
    # getattr(sounds, name) equivale a sounds.<name>
    if sfx_enabled:
        getattr(sounds, name).play()


def ensure_music():
    """Mantem a musica de fundo coerente com o toggle."""
    # PgZero expoe 'music' para trilhas em /music
    if music_enabled:
        music.play(BGM_NAME)
        music.set_volume(0.5)
    else:
        music.stop()


def get_move_input():
    """Le uma direcao do teclado e retorna (dx, dy) em grade."""
    # Retorna somente uma direcao por vez (prioridade em cascata)
    # Nao e permitido movimento diagonal
    if keyboard.left or keyboard.a:
        return (-1, 0)
    if keyboard.right or keyboard.d:
        return (1, 0)
    if keyboard.up or keyboard.w:
        return (0, -1)
    if keyboard.down or keyboard.s:
        return (0, 1)
    return (0, 0)


def floor_tile(x, y):
    """Escolhe um tile de piso em padrao xadrez."""
    is_even = (x + y) % 2 == 0
    if is_even:
        return "floor_grass_0"
    return "floor_grass_1"


def build_map():
    """Constroi paredes de borda e alguns obstaculos internos."""
    blocked_cells.clear()

    # Bordas solidas (parede) para impedir saida do mapa
    for x in range(GRID_W):
        blocked_cells.add((x, 0))
        blocked_cells.add((x, GRID_H - 1))
    for y in range(GRID_H):
        blocked_cells.add((0, y))
        blocked_cells.add((GRID_W - 1, y))

    # Obstaculos internos fixos (arbustos)
    bushes = {
        (4, 4), (5, 4), (6, 4),
        (10, 7), (11, 7),
        (16, 10), (17, 10), (18, 10),
        (8, 13), (9, 13),
    }
    blocked_cells.update(bushes)



# ------------------------------------------------------------
# Classe Base: movimento em grade + animacao de sprite
# ------------------------------------------------------------

class AnimatedGridActor:
    """Entidade que se move celula-a-celula (suavemente em pixels) e anima frames."""

    def __init__(self, idle_frames, move_frames, cx, cy, speed):
        # Conjuntos de frames (nomes de imagens) para idle e movimento
        self.idle_frames = idle_frames
        self.move_frames = move_frames

        # Velocidade em pixels/segundo (usada com dt)
        self.speed = speed

        # Estado logico (celula) e estado visual (pixels)
        self.cell = [cx, cy]
        self.pos = list(cell_center(cx, cy))

        # Destino em grade; None indica que a entidade esta parada (sem deslocamento em andamento)
        self.target_cell = None

        # Direcao facing em grade (usada para tiro e/ou orientacao)
        self.facing = (0, 1)

        # Estado da animacao
        self.anim_frames = idle_frames
        self.frame_index = 0
        self.frame_timer = 0.0

        # Actor do PgZero responsavel por desenhar o sprite
        self.actor = Actor(self.anim_frames[0], pos=self.pos)

    def request_move(self, dx, dy):
        """Solicita movimento para celula vizinha (se livre) quando nao ha movimento em curso."""
        # Se ja esta caminhando para uma celula, ignora nova solicitacao
        if self.target_cell is not None:
            return

        # Celula vizinha
        nx = self.cell[0] + dx
        ny = self.cell[1] + dy

        # So define alvo se a celula destino nao estiver bloqueada
        if not is_blocked((nx, ny)):
            self.target_cell = (nx, ny)
            self.facing = (dx, dy)

    def _update_animation(self, dt, moving):
        """Atualiza a animacao trocando frames em loop conforme estado (idle/move)."""
        # Seleciona frames e step_time conforme movimento
        if moving:
            frames = self.move_frames
            step_time = ANIM_MOVE_STEP / FPS
        else:
            frames = self.idle_frames
            step_time = ANIM_IDLE_STEP / FPS

        # Se o conjunto de frames mudou (idle -> move ou move -> idle), reinicia o ciclo
        if self.anim_frames is not frames:
            self.anim_frames = frames
            self.frame_index = 0
            self.frame_timer = 0.0

        # Acumula tempo e avanca frame quando ultrapassar step_time
        self.frame_timer += dt
        if self.frame_timer >= step_time:
            self.frame_timer -= step_time
            self.frame_index = (self.frame_index + 1) % len(self.anim_frames)

        # Aplica imagem do frame atual ao Actor
        self.actor.image = self.anim_frames[self.frame_index]

    def update(self, dt):
        """Move suavemente em direcao ao target_cell e atualiza animacao."""
        moving = self.target_cell is not None

        if moving:
            # Converte celula alvo para pixels (centro do tile)
            target_px = cell_center(*self.target_cell)

            # Vetor ate o alvo em pixels
            dx = target_px[0] - self.pos[0]
            dy = target_px[1] - self.pos[1]

            # Distancia euclidiana
            dist = math.hypot(dx, dy)

            # Passo deste frame (pixels) = velocidade * dt
            step = self.speed * dt

            # Chegada: snap para evitar erro acumulado
            if dist <= step:
                self.pos[0], self.pos[1] = target_px
                self.cell[0], self.cell[1] = self.target_cell
                self.target_cell = None
                moving = False
            else:
                # Avanca na direcao normalizada (dx/dist, dy/dist)
                self.pos[0] += dx / dist * step
                self.pos[1] += dy / dist * step

        # Sincroniza posicao do Actor com posicao em pixels
        self.actor.pos = self.pos

        # Atualiza frames conforme moving (apos possivel snap)
        self._update_animation(dt, moving)


class Player(AnimatedGridActor):
    """Jogador com vida e timer simples de invulnerabilidade apos dano."""

    def __init__(self, cx, cy):
        super().__init__(HERO_IDLE, HERO_MOVE, cx, cy, PLAYER_SPEED)
        self.health = 3
        self.invuln_timer = 0.0

    def update(self, dt):
        # Decrementa invulnerabilidade (se ativa)
        if self.invuln_timer > 0:
            self.invuln_timer -= dt
        super().update(dt)


class Enemy(AnimatedGridActor):
    """Inimigo que patrulha escolhendo alvos aleatorios dentro de um territorio."""

    def __init__(self, cx, cy, territory, kind="a"):
        # Selecao de frames por tipo
        if kind == "b":
            idle_frames = ENEMY_B_IDLE
            move_frames = ENEMY_B_MOVE
        else:
            idle_frames = ENEMY_A_IDLE
            move_frames = ENEMY_A_MOVE

        super().__init__(idle_frames, move_frames, cx, cy, ENEMY_SPEED)

        # Territorio em grade (Rect)
        self.territory = territory

        # Tempo de espera quando estiver parado antes de escolher novo alvo
        self.wait_timer = 0.0

    def pick_target(self):
        """Sorteia uma celula livre dentro do territorio e define como target_cell."""
        # Tenta N vezes evitar escolher celula bloqueada ou a propria celula atual
        for _ in range(30):
            tx = random.randint(self.territory.left, self.territory.right - 1)
            ty = random.randint(self.territory.top, self.territory.bottom - 1)

            candidate = (tx, ty)
            is_free = not is_blocked(candidate)
            is_same_cell = candidate == tuple(self.cell)

            if is_free and not is_same_cell:
                self.target_cell = candidate
                return

    def update(self, dt):
        # Quando nao ha destino, aguarda um intervalo e entao escolhe outro alvo
        if self.target_cell is None:
            self.wait_timer -= dt
            if self.wait_timer <= 0:
                self.pick_target()
                self.wait_timer = random.uniform(0.5, 1.5)

        super().update(dt)


class Bullet:
    """Projetil retilineo em pixels; removido ao sair da tela."""

    def __init__(self, pos, direction):
        # Posicao em pixels (lista mutavel)
        self.pos = [pos[0], pos[1]]

        # Direcao em grade (dx, dy); usada como vetor para deslocamento
        self.direction = direction

        # Actor do projetil (images/bullet.png)
        self.actor = Actor("bullet", pos=self.pos)

    def update(self, dt):
        # Atualiza posicao por movimento retilineo
        self.pos[0] += self.direction[0] * BULLET_SPEED * dt
        self.pos[1] += self.direction[1] * BULLET_SPEED * dt
        self.actor.pos = self.pos

    def offscreen(self):
        # Margem de 16 pixels para remocao fora da tela
        too_left = self.pos[0] < -16
        too_right = self.pos[0] > WIDTH + 16
        too_up = self.pos[1] < -16
        too_down = self.pos[1] > HEIGHT + 16

        if too_left or too_right or too_up or too_down:
            return True
        return False

# ------------------------------------------------------------
# Game setup and state changes
# ------------------------------------------------------------

def reset_game():
    """Inicia uma nova sessao de jogo."""
    global player, enemies, bullets, score, game_state

    build_map()

    # Player nasce em celula fixa
    player = Player(3, 3)

    # Inicializa inimigos: um por territorio
    enemies = []
    for territory in ENEMY_TERRITORIES:
        kind = random.choice(["a", "b"])
        enemy = spawn_enemy(kind, territory)
        enemies.append(enemy)

    # Sem projeteis no inicio
    bullets = []

    # Pontuacao inicial
    score = 0

    # Estado para gameplay
    game_state = STATE_PLAYING

    # Ajusta musica conforme toggle
    ensure_music()


def spawn_enemy(kind, territory):
    """Spawna um inimigo em celula livre dentro do territorio (evitando a celula do player)."""
    player_cell = tuple(player.cell)
    avoid = {player_cell}

    # Tentativas aleatorias
    for _ in range(60):
        cx = random.randint(territory.left, territory.right - 1)
        cy = random.randint(territory.top, territory.bottom - 1)
        candidate = (cx, cy)

        is_free = not is_blocked(candidate)
        is_safe = candidate not in avoid
        if is_free and is_safe:
            return Enemy(cx, cy, territory, kind)

    # Fallback: varredura deterministica do territorio
    for cx in range(territory.left, territory.right):
        for cy in range(territory.top, territory.bottom):
            candidate = (cx, cy)
            is_free = not is_blocked(candidate)
            is_safe = candidate not in avoid
            if is_free and is_safe:
                return Enemy(cx, cy, territory, kind)

    # Ultimo recurso: posiciona no canto superior esquerdo do territorio
    return Enemy(territory.left, territory.top, territory, kind)


def maintain_enemies():
    """Garante um minimo de inimigos simultaneos."""
    while len(enemies) < MIN_ENEMIES:
        territory = random.choice(ENEMY_TERRITORIES)
        kind = random.choice(["a", "b"])
        new_enemy = spawn_enemy(kind, territory)
        enemies.append(new_enemy)


def end_game():
    """Transita para tela de game over."""
    global game_state
    game_state = STATE_GAMEOVER


def win_game():
    """Transita para tela de vitoria."""
    global game_state
    game_state = STATE_WIN


def go_to_menu():
    """Volta ao menu."""
    global game_state
    game_state = STATE_MENU
    ensure_music()


def toggle_sound():
    """Toggle unico controlando musica e SFX."""
    global music_enabled, sfx_enabled
    music_enabled = not music_enabled
    sfx_enabled = music_enabled
    ensure_music()


# ------------------------------------------------------------
# Drawing (PgZero chama draw() a cada frame)
# ------------------------------------------------------------

def draw_menu():
    # Fundo solido
    screen.fill((20, 35, 20))

    # Titulo
    screen.draw.text(
        "MINI ROGUELIKE",
        center=(WIDTH // 2, 140),
        fontsize=52,
        color="white"
    )

    # Botoes
    screen.draw.filled_rect(btn_start, (40, 70, 40))
    screen.draw.filled_rect(btn_sound, (40, 70, 40))
    screen.draw.filled_rect(btn_exit, (40, 70, 40))

    screen.draw.text("START", center=btn_start.center, fontsize=32, color="white")

    # Texto do toggle de som
    if music_enabled:
        sound_label = "SOUND: ON"
    else:
        sound_label = "SOUND: OFF"
    screen.draw.text(sound_label, center=btn_sound.center, fontsize=28, color="white")

    screen.draw.text("EXIT", center=btn_exit.center, fontsize=32, color="white")


def draw_world():
    # Piso (blit em grid)
    for y in range(GRID_H):
        for x in range(GRID_W):
            tile_name = floor_tile(x, y)
            screen.blit(tile_name, (x * TILE, y * TILE))

    # Obstaculos internos (nao desenha paredes de borda para limpar visualmente)
    for (cx, cy) in blocked_cells:
        inside_x = 0 < cx < GRID_W - 1
        inside_y = 0 < cy < GRID_H - 1
        is_inside = inside_x and inside_y

        if is_inside:
            use_first = (cx + cy) % 2 == 0
            if use_first:
                bush = "obstacle_bush_0"
            else:
                bush = "obstacle_bush_1"
            screen.blit(bush, (cx * TILE, cy * TILE))

    # Entidades dinamicas
    for bullet in bullets:
        bullet.actor.draw()

    for enemy in enemies:
        enemy.actor.draw()

    player.actor.draw()

    # HUD
    screen.draw.text(f"Score: {score}", topleft=(10, 10), fontsize=24, color="white")
    screen.draw.text(f"HP: {player.health}", topleft=(10, 36), fontsize=24, color="white")
    screen.draw.text(f"Goal: {TARGET_SCORE}", topleft=(10, 62), fontsize=20, color="white")


def draw_status_panel(title, color):
    """Painel centralizado para telas de vitoria/derrota."""
    panel = Rect(160, 220, 480, 140)
    screen.draw.filled_rect(panel, (0, 0, 0))
    screen.draw.text(title, center=(WIDTH // 2, 270), fontsize=48, color=color)
    screen.draw.text("Click to return to menu", center=(WIDTH // 2, 320),
                     fontsize=24, color="white")


def draw_gameover():
    draw_world()
    draw_status_panel("GAME OVER", "red")


def draw_win():
    draw_world()
    draw_status_panel("YOU WIN!", "yellow")


def draw():
    # Roteamento por estado (uma tela por vez)
    if game_state == STATE_MENU:
        draw_menu()
        return
    if game_state == STATE_PLAYING:
        draw_world()
        return
    if game_state == STATE_WIN:
        draw_win()
        return
    draw_gameover()


# ------------------------------------------------------------
# Update loop (PgZero chama update(dt) a cada frame)
# ------------------------------------------------------------

def handle_player_input():
    """Solicita movimento apenas quando o player nao esta em deslocamento entre celulas."""
    if player.target_cell is None:
        dx, dy = get_move_input()
        has_direction = dx != 0 or dy != 0
        if has_direction:
            player.request_move(dx, dy)


def update_bullets(dt):
    """Atualiza projeteis e remove em colisao ou saida de tela."""
    global score

    # Itera em copia para permitir remocao da lista durante o loop
    for bullet in bullets[:]:
        bullet.update(dt)

        is_outside = bullet.offscreen()
        if is_outside:
            bullets.remove(bullet)
            continue

        # Deteccao simples: projetil como ponto dentro do bounding box do inimigo
        hit_enemy = None
        for enemy in enemies:
            bullet_hit = enemy.actor.collidepoint(bullet.pos)
            if bullet_hit:
                hit_enemy = enemy
                break

        if hit_enemy is not None:
            enemies.remove(hit_enemy)
            bullets.remove(bullet)

            score += 1
            play_sfx(SFX_HIT)

            if score >= TARGET_SCORE:
                win_game()
                return


def update_enemies(dt):
    """Atualiza inimigos e aplica dano por contato (com invulnerabilidade temporaria)."""
    is_invulnerable = player.invuln_timer > 0
    if is_invulnerable:
        for enemy in enemies:
            enemy.update(dt)
        return

    for enemy in enemies:
        enemy.update(dt)

        # Colisao retangulo-retangulo (bounding boxes)
        touching_player = enemy.actor.colliderect(player.actor)
        if touching_player:
            player.health -= 1
            player.invuln_timer = 1.0
            play_sfx(SFX_HIT)

            if player.health <= 0:
                end_game()
                return
            break


def update(dt):
    # Update ocorre apenas durante gameplay
    if game_state != STATE_PLAYING:
        return

    handle_player_input()
    player.update(dt)

    update_bullets(dt)
    if game_state != STATE_PLAYING:
        return

    update_enemies(dt)
    if game_state != STATE_PLAYING:
        return

    maintain_enemies()


# ------------------------------------------------------------
# Input events (PgZero chama automaticamente)
# ------------------------------------------------------------

def fire_bullet():
    """Cria um projetil na ultima direcao do player."""
    if len(bullets) >= MAX_BULLETS:
        return

    dx, dy = player.facing

    # Direcao padrao caso facing esteja nulo
    is_no_direction = dx == 0 and dy == 0
    if is_no_direction:
        dx = 0
        dy = -1

    # Posicao inicial deslocada do centro do player
    spawn_x = player.pos[0] + dx * BULLET_OFFSET
    spawn_y = player.pos[1] + dy * BULLET_OFFSET
    spawn_pos = (spawn_x, spawn_y)

    direction = (dx, dy)
    bullets.append(Bullet(spawn_pos, direction))

    play_sfx(SFX_SHOOT)


def on_key_down(key):
    # Teclas por estado
    if game_state == STATE_PLAYING:
        if key == keys.SPACE:
            fire_bullet()
        return

    if game_state == STATE_MENU:
        if key == keys.RETURN:
            play_sfx(SFX_MENU)
            reset_game()
        return

    if game_state == STATE_WIN:
        if key == keys.RETURN:
            go_to_menu()
        return


def on_mouse_down(pos):
    # Clique no menu: botoes
    if game_state == STATE_MENU:
        clicked_start = btn_start.collidepoint(pos)
        if clicked_start:
            play_sfx(SFX_MENU)
            reset_game()
            return

        clicked_sound = btn_sound.collidepoint(pos)
        if clicked_sound:
            toggle_sound()
            play_sfx(SFX_MENU)
            return

        clicked_exit = btn_exit.collidepoint(pos)
        if clicked_exit:
            raise SystemExit
        return

    # Clique em telas de fim: volta ao menu
    is_gameover = game_state == STATE_GAMEOVER
    is_win = game_state == STATE_WIN
    if is_gameover or is_win:
        go_to_menu()
        return


# ------------------------------------------------------------
# Boot the game (executa uma vez ao carregar o arquivo)
# ------------------------------------------------------------

build_map()
ensure_music()
