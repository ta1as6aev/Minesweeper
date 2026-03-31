import pygame
import sys
import random
import math

pygame.init()

W, H = 580, 700
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Block Blast!")
clock = pygame.time.Clock()

# ── Colors ───────────────────────────────────────────────────────────────────
BG         = (12, 12, 22)
GRID_BG    = (22, 22, 38)
GRID_LINE  = (35, 35, 55)
WHITE      = (255, 255, 255)
GREY       = (120, 120, 150)
DARK       = (20, 20, 35)
BTN_NORM   = (40, 40, 65)
BTN_HOV    = (65, 65, 100)
CLEAR_FLASH= (255, 255, 180)

BLOCK_COLORS = [
    (255, 80,  80),   # red
    (80,  180, 255),  # blue
    (80,  220, 120),  # green
    (255, 200, 50),   # yellow
    (200, 100, 255),  # purple
    (255, 140, 50),   # orange
    (50,  220, 200),  # teal
]

# ── Fonts ─────────────────────────────────────────────────────────────────────
f_title = pygame.font.SysFont("Arial Black", 32, bold=True)
f_big   = pygame.font.SysFont("Arial Black", 26, bold=True)
f_med   = pygame.font.SysFont("Arial Black", 18, bold=True)
f_sm    = pygame.font.SysFont("Arial", 15)
f_xs    = pygame.font.SysFont("Arial", 13)

# ── Grid settings ─────────────────────────────────────────────────────────────
COLS, ROWS = 8, 8
CELL       = 56
GX         = (W - COLS * CELL) // 2   # grid left
GY         = 110                        # grid top

# ── Block shapes (list of (row, col) offsets) ─────────────────────────────────
SHAPES = [
    # Single
    [(0,0)],
    # Dominoes
    [(0,0),(0,1)],
    [(0,0),(1,0)],
    # Triominoes
    [(0,0),(0,1),(0,2)],
    [(0,0),(1,0),(2,0)],
    [(0,0),(0,1),(1,0)],
    [(0,0),(0,1),(1,1)],
    [(0,0),(1,0),(1,1)],
    [(1,0),(1,1),(0,1)],
    # L shapes
    [(0,0),(1,0),(2,0),(2,1)],
    [(0,0),(0,1),(0,2),(1,0)],
    [(0,0),(0,1),(0,2),(1,2)],
    [(0,0),(1,0),(2,0),(0,1)],
    # T shape
    [(0,0),(0,1),(0,2),(1,1)],
    [(0,0),(1,0),(2,0),(1,1)],
    # Squares
    [(0,0),(0,1),(1,0),(1,1)],
    # Big L
    [(0,0),(1,0),(2,0),(3,0)],
    [(0,0),(0,1),(0,2),(0,3)],
    # Z / S
    [(0,0),(0,1),(1,1),(1,2)],
    [(0,1),(0,2),(1,0),(1,1)],
    # 3x3 corner
    [(0,0),(0,1),(0,2),(1,0),(2,0)],
    [(0,0),(0,1),(0,2),(1,0),(1,1),(1,2),(2,0),(2,1),(2,2)],  # full 3x3
]

# ── Helpers ───────────────────────────────────────────────────────────────────

def blit_center(surf, y):
    screen.blit(surf, (W//2 - surf.get_width()//2, y))


def draw_btn(text, rect, border=GREY, col=WHITE, font=f_sm):
    mx, my = pygame.mouse.get_pos()
    hov = rect.collidepoint(mx, my)
    pygame.draw.rect(screen, BTN_HOV if hov else BTN_NORM, rect, border_radius=16)
    pygame.draw.rect(screen, border, rect, 2, border_radius=16)
    t = font.render(text, True, col)
    screen.blit(t, (rect.centerx - t.get_width()//2, rect.centery - t.get_height()//2))


def draw_rounded_cell(surface, color, x, y, size, radius=8, alpha=255):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(s, (*color, alpha), (0, 0, size, size), border_radius=radius)
    # Shine
    shine = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(shine, (255,255,255,40), (2, 2, size-4, size//3), border_radius=radius)
    s.blit(shine, (0,0))
    surface.blit(s, (x, y))


def new_piece():
    shape = random.choice(SHAPES)
    color = random.choice(BLOCK_COLORS)
    return {"shape": shape, "color": color}


def can_place(grid, shape, row, col):
    for dr, dc in shape:
        r, c = row + dr, col + dc
        if r < 0 or r >= ROWS or c < 0 or c >= COLS:
            return False
        if grid[r][c] is not None:
            return False
    return True


def place_piece(grid, shape, row, col, color):
    for dr, dc in shape:
        grid[row+dr][col+dc] = color


def check_and_clear(grid):
    rows_to_clear = [r for r in range(ROWS) if all(grid[r][c] is not None for c in range(COLS))]
    cols_to_clear = [c for c in range(COLS) if all(grid[r][c] is not None for r in range(ROWS))]
    cleared = set()
    for r in rows_to_clear:
        for c in range(COLS):
            cleared.add((r, c))
    for c in cols_to_clear:
        for r in range(ROWS):
            cleared.add((r, c))
    for r, c in cleared:
        grid[r][c] = None
    lines = len(rows_to_clear) + len(cols_to_clear)
    return lines, cleared


def any_piece_fits(grid, pieces):
    for piece in pieces:
        if piece is None:
            continue
        for r in range(ROWS):
            for c in range(COLS):
                if can_place(grid, piece["shape"], r, c):
                    return True
    return False


def shape_bounds(shape):
    rows = [r for r, c in shape]
    cols = [c for r, c in shape]
    return min(rows), min(cols), max(rows), max(cols)


# ── Draw grid ─────────────────────────────────────────────────────────────────

def draw_grid(grid, flash_cells=None, ghost_cells=None, ghost_color=None):
    # Background
    bg_rect = pygame.Rect(GX - 6, GY - 6, COLS*CELL + 12, ROWS*CELL + 12)
    pygame.draw.rect(screen, GRID_BG, bg_rect, border_radius=14)
    pygame.draw.rect(screen, GRID_LINE, bg_rect, 2, border_radius=14)

    for r in range(ROWS):
        for c in range(COLS):
            x = GX + c * CELL
            y = GY + r * CELL
            cell = grid[r][c]

            if flash_cells and (r, c) in flash_cells:
                draw_rounded_cell(screen, CLEAR_FLASH, x+2, y+2, CELL-4)
            elif cell:
                draw_rounded_cell(screen, cell, x+2, y+2, CELL-4)
            else:
                # Ghost preview
                if ghost_cells and (r, c) in ghost_cells and ghost_color:
                    draw_rounded_cell(screen, ghost_color, x+2, y+2, CELL-4, alpha=90)
                else:
                    # Empty cell dot
                    pygame.draw.rect(screen, GRID_LINE, (x+2, y+2, CELL-4, CELL-4), border_radius=6)

    # Grid lines
    for r in range(1, ROWS):
        pygame.draw.line(screen, (40,40,60), (GX, GY + r*CELL), (GX + COLS*CELL, GY + r*CELL), 1)
    for c in range(1, COLS):
        pygame.draw.line(screen, (40,40,60), (GX + c*CELL, GY), (GX + c*CELL, GY + ROWS*CELL), 1)


# ── Draw tray pieces ──────────────────────────────────────────────────────────

TRAY_Y    = GY + ROWS*CELL + 28
TRAY_CELL = 22
TRAY_SLOTS = [W//4, W//2, 3*W//4]

def draw_tray(pieces, selected_idx, dragging_idx, drag_pos):
    label = f_xs.render("Choose a block to place", True, GREY)
    blit_center(label, TRAY_Y - 18)

    for i, slot_cx in enumerate(TRAY_SLOTS):
        piece = pieces[i]
        if piece is None:
            continue
        if i == dragging_idx:
            continue  # drawn separately while dragging

        shape = piece["shape"]
        color = piece["color"]
        min_r, min_c, max_r, max_c = shape_bounds(shape)
        sh = (max_r - min_r + 1) * TRAY_CELL
        sw = (max_c - min_c + 1) * TRAY_CELL
        ox = slot_cx - sw // 2
        oy = TRAY_Y + 10

        # Highlight selected
        if i == selected_idx:
            glow = pygame.Surface((sw + 16, sh + 16), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*color, 50), glow.get_rect(), border_radius=10)
            screen.blit(glow, (ox - 8, oy - 8))

        for dr, dc in shape:
            r2, c2 = dr - min_r, dc - min_c
            x = ox + c2 * TRAY_CELL
            y = oy + r2 * TRAY_CELL
            draw_rounded_cell(screen, color, x, y, TRAY_CELL - 2, radius=4)

    # Draw dragging piece large
    if dragging_idx is not None and pieces[dragging_idx]:
        piece = pieces[dragging_idx]
        shape = piece["shape"]
        color = piece["color"]
        min_r, min_c, _, _ = shape_bounds(shape)
        for dr, dc in shape:
            r2, c2 = dr - min_r, dc - min_c
            x = drag_pos[0] + c2 * CELL - CELL // 2
            y = drag_pos[1] + r2 * CELL - CELL // 2
            draw_rounded_cell(screen, color, x, y, CELL - 4, radius=8, alpha=220)


def get_tray_piece_at(mx, my, pieces):
    for i, slot_cx in enumerate(TRAY_SLOTS):
        piece = pieces[i]
        if piece is None:
            continue
        shape = piece["shape"]
        min_r, min_c, max_r, max_c = shape_bounds(shape)
        sw = (max_c - min_c + 1) * TRAY_CELL
        sh = (max_r - min_r + 1) * TRAY_CELL
        ox = slot_cx - sw // 2
        oy = TRAY_Y + 10
        rect = pygame.Rect(ox - 10, oy - 10, sw + 20, sh + 20)
        if rect.collidepoint(mx, my):
            return i
    return None


def mouse_to_grid(mx, my):
    c = (mx - GX) // CELL
    r = (my - GY) // CELL
    return int(r), int(c)


# ── Screens ───────────────────────────────────────────────────────────────────

def draw_menu(best):
    screen.fill(BG)
    t = f_title.render("BLOCK BLAST!", True, WHITE)
    blit_center(t, 80)

    # Draw decorative blocks
    colors = BLOCK_COLORS
    for i, col in enumerate(colors):
        x = W//2 - len(colors)*18 + i*36
        draw_rounded_cell(screen, col, x, 140, 28, radius=6)

    sub = f_sm.render("Place blocks, clear lines, survive!", True, GREY)
    blit_center(sub, 190)

    best_t = f_med.render(f"Best Score: {best}", True, (255, 215, 0))
    blit_center(best_t, 230)

    play_btn = pygame.Rect(W//2 - 110, 300, 220, 60)
    draw_btn("PLAY!", play_btn, (80, 220, 120), WHITE, f_big)

    how = [
        "Drag blocks from the bottom tray",
        "onto the grid to place them.",
        "Fill a full row or column to clear it!",
        "Game over when no blocks fit.",
    ]
    for i, line in enumerate(how):
        t2 = f_xs.render(line, True, GREY)
        blit_center(t2, 390 + i * 20)

    # Credits
    made_by = f_xs.render("Made by ta1as6aev", True, (255, 215, 0))
    blit_center(made_by, H - 52)
    github = f_xs.render("github.com/ta1as6aev/My-projects", True, (80, 180, 255))
    blit_center(github, H - 34)
    gh_sub = f_xs.render("my first project, classic mini-game", True, GREY)
    blit_center(gh_sub, H - 17)

    return play_btn


def draw_gameover(score, best):
    ov = pygame.Surface((W, H), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 200))
    screen.blit(ov, (0, 0))

    panel = pygame.Rect(W//2 - 160, H//2 - 160, 320, 320)
    pygame.draw.rect(screen, (25, 25, 42), panel, border_radius=20)
    pygame.draw.rect(screen, (80, 80, 120), panel, 2, border_radius=20)

    t1 = f_big.render("GAME OVER", True, (255, 80, 80))
    screen.blit(t1, (panel.centerx - t1.get_width()//2, panel.y + 30))

    t2 = f_med.render(f"Score: {score}", True, WHITE)
    screen.blit(t2, (panel.centerx - t2.get_width()//2, panel.y + 90))

    t3 = f_med.render(f"Best: {best}", True, (255, 215, 0))
    screen.blit(t3, (panel.centerx - t3.get_width()//2, panel.y + 130))

    msg = "New Best!" if score >= best else "Try again!"
    t4 = f_sm.render(msg, True, (80, 220, 120) if score >= best else GREY)
    screen.blit(t4, (panel.centerx - t4.get_width()//2, panel.y + 175))

    retry_btn = pygame.Rect(panel.centerx - 90, panel.y + 215, 180, 48)
    draw_btn("PLAY AGAIN", retry_btn, (80,220,120), WHITE, f_med)
    menu_btn  = pygame.Rect(panel.centerx - 90, panel.y + 273, 180, 38)
    draw_btn("MAIN MENU", menu_btn, GREY, GREY, f_xs)
    return retry_btn, menu_btn


# ── Main ──────────────────────────────────────────────────────────────────────

def new_game():
    grid   = [[None]*COLS for _ in range(ROWS)]
    pieces = [new_piece(), new_piece(), new_piece()]
    return grid, pieces, 0


def main():
    best   = 0
    state  = "menu"  # menu | playing | gameover
    grid, pieces, score = new_game()

    selected_idx  = None
    dragging_idx  = None
    drag_pos      = (0, 0)
    flash_cells   = set()
    flash_timer   = 0
    score_popups  = []  # [(text, x, y, life)]

    retry_btn_rect = None
    menu_btn_rect  = None
    play_btn_rect  = None

    while True:
        clock.tick(60)
        mx, my = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            # ── MENU ──────────────────────────────────────────────────────
            if state == "menu":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if play_btn_rect and play_btn_rect.collidepoint(mx, my):
                        grid, pieces, score = new_game()
                        state = "playing"

            # ── GAME OVER ─────────────────────────────────────────────────
            elif state == "gameover":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if retry_btn_rect and retry_btn_rect.collidepoint(mx, my):
                        grid, pieces, score = new_game()
                        state = "playing"
                    if menu_btn_rect and menu_btn_rect.collidepoint(mx, my):
                        state = "menu"

            # ── PLAYING ───────────────────────────────────────────────────
            elif state == "playing":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    idx = get_tray_piece_at(mx, my, pieces)
                    if idx is not None:
                        dragging_idx = idx
                        drag_pos = (mx, my)

                if event.type == pygame.MOUSEMOTION:
                    if dragging_idx is not None:
                        drag_pos = (mx, my)

                if event.type == pygame.MOUSEBUTTONUP:
                    if dragging_idx is not None:
                        piece = pieces[dragging_idx]
                        shape = piece["shape"]
                        color = piece["color"]
                        min_r, min_c, _, _ = shape_bounds(shape)

                        # Snap to grid
                        gr, gc = mouse_to_grid(mx, my)
                        gr -= min_r; gc -= min_c

                        if can_place(grid, shape, gr, gc):
                            place_piece(grid, shape, gr, gc, color)
                            placed_cells = {(gr+dr, gc+dc) for dr,dc in shape}

                            # Score for placing
                            score += len(shape)

                            # Clear lines
                            lines, cleared = check_and_clear(grid)
                            if lines > 0:
                                flash_cells = cleared
                                flash_timer = 18
                                pts = lines * 40 + (lines - 1) * 20
                                score += pts
                                score_popups.append([f"+{pts}", W//2, GY + ROWS*CELL//2, 60])

                            if score > best:
                                best = score

                            pieces[dragging_idx] = None

                            # Refill tray if all used
                            if all(p is None for p in pieces):
                                pieces = [new_piece(), new_piece(), new_piece()]

                            # Check game over
                            if not any_piece_fits(grid, pieces):
                                state = "gameover"

                        dragging_idx = None
                        selected_idx = None

        # Flash timer
        if flash_timer > 0:
            flash_timer -= 1
            if flash_timer == 0:
                flash_cells = set()

        # Score popups
        score_popups = [[t, x, y-1.2, l-1] for t,x,y,l in score_popups if l > 0]

        # ── DRAW ──────────────────────────────────────────────────────────
        screen.fill(BG)

        if state == "menu":
            play_btn_rect = draw_menu(best)

        elif state in ("playing", "gameover"):
            # Header
            t = f_title.render("BLOCK BLAST!", True, WHITE)
            blit_center(t, 18)

            sc_lbl = f_xs.render("SCORE", True, GREY)
            sc_val = f_big.render(str(score), True, WHITE)
            screen.blit(sc_lbl, (GX, 62))
            screen.blit(sc_val, (GX, 76))

            bs_lbl = f_xs.render("BEST", True, GREY)
            bs_val = f_med.render(str(best), True, (255, 215, 0))
            screen.blit(bs_lbl, (GX + COLS*CELL - bs_val.get_width(), 62))
            screen.blit(bs_val, (GX + COLS*CELL - bs_val.get_width(), 76))

            # Ghost preview
            ghost_cells = set()
            ghost_color = None
            if dragging_idx is not None and pieces[dragging_idx]:
                piece = pieces[dragging_idx]
                shape = piece["shape"]
                ghost_color = piece["color"]
                min_r, min_c, _, _ = shape_bounds(shape)
                gr, gc = mouse_to_grid(*drag_pos)
                gr -= min_r; gc -= min_c
                if can_place(grid, shape, gr, gc):
                    ghost_cells = {(gr+dr, gc+dc) for dr,dc in shape}

            draw_grid(grid, flash_cells if flash_timer > 0 else None, ghost_cells, ghost_color)
            draw_tray(pieces, selected_idx, dragging_idx, drag_pos)

            # Score popups
            for t2, x, y, l in score_popups:
                alpha = min(255, int(l * 5))
                ps = f_big.render(t2, True, (255, 220, 50))
                ps.set_alpha(alpha)
                screen.blit(ps, (int(x - ps.get_width()//2), int(y)))

            if state == "gameover":
                retry_btn_rect, menu_btn_rect = draw_gameover(score, best)

        pygame.display.flip()


if __name__ == "__main__":
    main()
