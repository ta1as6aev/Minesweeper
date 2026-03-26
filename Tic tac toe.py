import pygame
import sys
import random

pygame.init()

W, H = 500, 660
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Tic Tac Toe")
clock = pygame.time.Clock()

# ── Colors ──────────────────────────────────────────────────────────────────
BG         = (15, 15, 25)
DARK       = (25, 25, 40)
GRID_COL   = (60, 60, 90)
X_COLOR    = (255, 80,  80)
O_COLOR    = (80,  180, 255)
WIN_COLOR  = (255, 215, 0)
WHITE      = (255, 255, 255)
GREY       = (120, 120, 150)
BTN_NORM   = (40,  40,  65)
BTN_HOV    = (65,  65,  100)
GREEN      = (60,  200, 100)
YELLOW     = (255, 200, 50)
RED        = (220, 60,  60)

# ── Fonts ────────────────────────────────────────────────────────────────────
f_title = pygame.font.SysFont("Arial Black", 34, bold=True)
f_big   = pygame.font.SysFont("Arial Black", 26, bold=True)
f_med   = pygame.font.SysFont("Arial Black", 19, bold=True)
f_sm    = pygame.font.SysFont("Arial",        15)
f_xs    = pygame.font.SysFont("Arial",        13)

# ── Board layout ─────────────────────────────────────────────────────────────
BX, BY = 50, 130
CELL   = 130
BSZ    = CELL * 3

WIN_COMBOS = [
    [0,1,2],[3,4,5],[6,7,8],
    [0,3,6],[1,4,7],[2,5,8],
    [0,4,8],[2,4,6],
]

# ── Screens ──────────────────────────────────────────────────────────────────
S_MENU       = "menu"
S_DIFFICULTY = "difficulty"
S_PICK_SIDE  = "pick_side"
S_GAME_PVP   = "pvp"
S_GAME_AI    = "vs_ai"


# ── Helpers ──────────────────────────────────────────────────────────────────

def draw_btn(text, rect, border_color=GRID_COL, text_color=WHITE, font=f_med):
    mx, my = pygame.mouse.get_pos()
    hov = rect.collidepoint(mx, my)
    pygame.draw.rect(screen, BTN_HOV if hov else BTN_NORM, rect, border_radius=18)
    pygame.draw.rect(screen, border_color, rect, 2, border_radius=18)
    t = font.render(text, True, text_color)
    screen.blit(t, (rect.centerx - t.get_width()//2, rect.centery - t.get_height()//2))
    return hov


def blit_center(surf, y):
    screen.blit(surf, (W//2 - surf.get_width()//2, y))


def check_winner(board):
    for combo in WIN_COMBOS:
        a, b, c = combo
        if board[a] and board[a] == board[b] == board[c]:
            return board[a], combo
    if all(board):
        return "draw", None
    return None, None


def cell_from_mouse(mx, my):
    if not (BX <= mx <= BX + BSZ and BY <= my <= BY + BSZ):
        return None
    col = (mx - BX) // CELL
    row = (my - BY) // CELL
    idx = int(row * 3 + col)
    return idx if 0 <= idx <= 8 else None


def draw_x(cx, cy, size=80, alpha=255):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    m = size // 6
    pygame.draw.line(s, (*X_COLOR, alpha), (m, m), (size-m, size-m), 8)
    pygame.draw.line(s, (*X_COLOR, alpha), (size-m, m), (m, size-m), 8)
    screen.blit(s, (cx - size//2, cy - size//2))


def draw_o(cx, cy, size=80, alpha=255):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(s, (*O_COLOR, alpha), (size//2, size//2), size//2 - size//8, 8)
    screen.blit(s, (cx - size//2, cy - size//2))


# ── AI ───────────────────────────────────────────────────────────────────────

def minimax(board, is_max, ai_sym, player_sym):
    w, _ = check_winner(board)
    if w == ai_sym:     return 10
    if w == player_sym: return -10
    if w == "draw":     return 0
    empty = [i for i in range(9) if not board[i]]
    if not empty:       return 0
    scores = []
    for i in empty:
        board[i] = ai_sym if is_max else player_sym
        scores.append(minimax(board, not is_max, ai_sym, player_sym))
        board[i] = None
    return max(scores) if is_max else min(scores)


def ai_move(board, difficulty, ai_sym):
    player_sym = "O" if ai_sym == "X" else "X"
    empty = [i for i in range(9) if not board[i]]
    if not empty:
        return None

    if difficulty == "easy":
        return random.choice(empty)

    if difficulty == "mid":
        # 60% smart, 40% random
        if random.random() < 0.6:
            return smart_move(board, ai_sym, player_sym)
        return random.choice(empty)

    # hard — full minimax
    best_score, best_cell = -999, None
    for i in empty:
        board[i] = ai_sym
        score = minimax(board, False, ai_sym, player_sym)
        board[i] = None
        if score > best_score:
            best_score, best_cell = score, i
    return best_cell


def smart_move(board, ai_sym, player_sym):
    empty = [i for i in range(9) if not board[i]]
    # Win
    for i in empty:
        board[i] = ai_sym
        w, _ = check_winner(board)
        board[i] = None
        if w == ai_sym:
            return i
    # Block
    for i in empty:
        board[i] = player_sym
        w, _ = check_winner(board)
        board[i] = None
        if w == player_sym:
            return i
    if not board[4]: return 4
    corners = [i for i in [0,2,6,8] if not board[i]]
    if corners: return random.choice(corners)
    return random.choice(empty)


# ── Draw screens ─────────────────────────────────────────────────────────────

def draw_menu():
    screen.fill(BG)
    t = f_title.render("TIC TAC TOE", True, WHITE)
    blit_center(t, 55)
    sub = f_sm.render("Choose a game mode", True, GREY)
    blit_center(sub, 105)

    btns = []
    opts = [
        ("VS Computer", S_GAME_AI, O_COLOR),
        ("2 Players",   S_GAME_PVP, X_COLOR),
    ]
    for i, (label, mode, col) in enumerate(opts):
        r = pygame.Rect(W//2 - 140, 160 + i*100, 280, 65)
        draw_btn(label, r, col)
        btns.append((r, mode))

    hint = f_xs.render("X always goes first!", True, GREY)
    blit_center(hint, H - 35)
    return btns


def draw_difficulty_screen():
    screen.fill(BG)
    t = f_title.render("DIFFICULTY", True, WHITE)
    blit_center(t, 55)
    sub = f_sm.render("How hard should the AI be?", True, GREY)
    blit_center(sub, 105)

    btns = []
    opts = [
        ("Easy",   "easy",   GREEN),
        ("Medium", "mid",    YELLOW),
        ("Hard",   "hard",   RED),
    ]
    for i, (label, diff, col) in enumerate(opts):
        r = pygame.Rect(W//2 - 120, 160 + i*100, 240, 65)
        draw_btn(label, r, col, WHITE)
        btns.append((r, diff))

    back = pygame.Rect(W//2 - 70, H - 70, 140, 40)
    draw_btn("Back", back, GREY, GREY, f_sm)
    return btns, back


def draw_pick_side_screen():
    screen.fill(BG)
    t = f_title.render("PICK YOUR SIDE", True, WHITE)
    blit_center(t, 55)
    sub = f_sm.render("Who do you want to play as?", True, GREY)
    blit_center(sub, 105)

    rx = pygame.Rect(W//2 - 160, 185, 140, 140)
    ro = pygame.Rect(W//2 + 20,  185, 140, 140)

    mx, my = pygame.mouse.get_pos()
    for r, col in [(rx, X_COLOR), (ro, O_COLOR)]:
        hov = r.collidepoint(mx, my)
        pygame.draw.rect(screen, BTN_HOV if hov else BTN_NORM, r, border_radius=18)
        pygame.draw.rect(screen, col, r, 3, border_radius=18)

    draw_x(rx.centerx, rx.centery, 80)
    draw_o(ro.centerx, ro.centery, 80)

    xl = f_med.render("Play as X", True, X_COLOR)
    ol = f_med.render("Play as O", True, O_COLOR)
    blit_center(xl, rx.bottom + 8)
    blit_center(ol, ro.bottom + 8)

    back = pygame.Rect(W//2 - 70, H - 70, 140, 40)
    draw_btn("Back", back, GREY, GREY, f_sm)
    return rx, ro, back


def draw_game(board, win_combo, hover_cell, scores, screen_mode, turn,
              anim_cells, player_sym, ai_sym, difficulty):
    screen.fill(BG)

    # Title
    t = f_title.render("TIC TAC TOE", True, WHITE)
    blit_center(t, 12)

    # Score bar
    sb = pygame.Rect(30, 58, W - 60, 42)
    pygame.draw.rect(screen, DARK, sb, border_radius=12)
    pygame.draw.rect(screen, GRID_COL, sb, 2, border_radius=12)

    xl  = f_med.render("X", True, X_COLOR)
    xsc = f_med.render(str(scores["X"]), True, WHITE)
    dl  = f_xs.render("DRAWS", True, GREY)
    dsc = f_med.render(str(scores["D"]), True, GREY)
    ol  = f_med.render("O", True, O_COLOR)
    osc = f_med.render(str(scores["O"]), True, WHITE)

    screen.blit(xl,  (50,  67)); screen.blit(xsc, (75,  67))
    screen.blit(dl,  (W//2 - dl.get_width()//2,  71))
    screen.blit(dsc, (W//2 + 22, 67))
    screen.blit(ol,  (W - 100, 67)); screen.blit(osc, (W - 75, 67))

    # Grid lines
    for i in range(1, 3):
        pygame.draw.line(screen, GRID_COL, (BX + CELL*i, BY+8),       (BX + CELL*i, BY+BSZ-8), 4)
        pygame.draw.line(screen, GRID_COL, (BX+8,        BY + CELL*i), (BX+BSZ-8,   BY + CELL*i), 4)

    # Hover
    if hover_cell is not None and 0 <= hover_cell <= 8 and not board[hover_cell]:
        r, c = hover_cell//3, hover_cell%3
        hs = pygame.Surface((CELL-8, CELL-8), pygame.SRCALPHA)
        hs.fill((255,255,255,18))
        screen.blit(hs, (BX + c*CELL+4, BY + r*CELL+4))

    # Win highlight
    if win_combo:
        for idx in win_combo:
            r, c = idx//3, idx%3
            ws = pygame.Surface((CELL-8, CELL-8), pygame.SRCALPHA)
            ws.fill((255,215,0,40))
            screen.blit(ws, (BX + c*CELL+4, BY + r*CELL+4))

    # Pieces
    for i, val in enumerate(board):
        r, c = i//3, i%3
        cx = BX + c*CELL + CELL//2
        cy = BY + r*CELL + CELL//2
        alpha = min(255, anim_cells.get(i, 0) * 15)
        if val == "X": draw_x(cx, cy, 80, alpha)
        elif val == "O": draw_o(cx, cy, 80, alpha)

    # Win line
    if win_combo:
        a, ce = win_combo[0], win_combo[2]
        r1,c1 = a//3, a%3
        r2,c2 = ce//3, ce%3
        sx = BX + c1*CELL + CELL//2; sy = BY + r1*CELL + CELL//2
        ex = BX + c2*CELL + CELL//2; ey = BY + r2*CELL + CELL//2
        pygame.draw.line(screen, WIN_COLOR, (sx,sy), (ex,ey), 6)

    # Turn label
    if not win_combo:
        if screen_mode == S_GAME_AI:
            if turn == player_sym:
                txt = "Your turn"
                col = X_COLOR if player_sym == "X" else O_COLOR
            else:
                txt = f"AI thinking... ({difficulty})"
                col = O_COLOR if ai_sym == "O" else X_COLOR
        else:
            txt = f"{turn}'s turn"
            col = X_COLOR if turn == "X" else O_COLOR
        tm = f_med.render(txt, True, col)
        blit_center(tm, BY + BSZ + 14)

    # Buttons
    restart_btn = pygame.Rect(W//2 - 95, BY + BSZ + 48, 190, 44)
    menu_btn    = pygame.Rect(W//2 - 95, BY + BSZ + 102, 190, 44)
    draw_btn("RESTART",   restart_btn, GRID_COL)
    draw_btn("MAIN MENU", menu_btn,    GREY, GREY, f_sm)
    return restart_btn, menu_btn


# ── Main loop ─────────────────────────────────────────────────────────────────

def main():
    screen_mode = S_MENU
    difficulty  = "mid"
    player_sym  = "X"
    ai_sym      = "O"

    board      = [None] * 9
    turn       = "X"
    win_combo  = None
    winner     = None
    scores     = {"X": 0, "O": 0, "D": 0}
    anim_cells = {}
    ai_delay   = 0

    # Store rects from last frame for click detection
    last_restart = None
    last_menu    = None

    def reset():
        nonlocal board, turn, win_combo, winner, anim_cells, ai_delay
        board = [None] * 9
        turn  = "X"
        win_combo = None
        winner    = None
        anim_cells = {}
        ai_delay   = 0
        # If player chose O, AI goes first
        if screen_mode == S_GAME_AI and player_sym == "O":
            ai_delay = 35

    while True:
        clock.tick(60)
        mx, my = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN:

                # ── MENU ──────────────────────────────────────────────────
                if screen_mode == S_MENU:
                    btns = draw_menu()
                    for rect, mode in btns:
                        if rect.collidepoint(mx, my):
                            if mode == S_GAME_AI:
                                screen_mode = S_DIFFICULTY
                            else:
                                screen_mode = S_GAME_PVP
                                reset()

                # ── DIFFICULTY ────────────────────────────────────────────
                elif screen_mode == S_DIFFICULTY:
                    btns, back = draw_difficulty_screen()
                    if back.collidepoint(mx, my):
                        screen_mode = S_MENU
                    for rect, diff in btns:
                        if rect.collidepoint(mx, my):
                            difficulty = diff
                            screen_mode = S_PICK_SIDE

                # ── PICK SIDE ─────────────────────────────────────────────
                elif screen_mode == S_PICK_SIDE:
                    rx, ro, back = draw_pick_side_screen()
                    if back.collidepoint(mx, my):
                        screen_mode = S_DIFFICULTY
                    elif rx.collidepoint(mx, my):
                        player_sym  = "X"; ai_sym = "O"
                        screen_mode = S_GAME_AI
                        reset()
                    elif ro.collidepoint(mx, my):
                        player_sym  = "O"; ai_sym = "X"
                        screen_mode = S_GAME_AI
                        reset()

                # ── GAME ──────────────────────────────────────────────────
                elif screen_mode in (S_GAME_PVP, S_GAME_AI):
                    # Buttons from last drawn frame
                    if last_restart and last_restart.collidepoint(mx, my):
                        reset(); continue
                    if last_menu and last_menu.collidepoint(mx, my):
                        screen_mode = S_MENU; reset(); continue

                    # Place piece (only player's turn, no winner yet)
                    if not win_combo:
                        if screen_mode == S_GAME_PVP or turn == player_sym:
                            cell = cell_from_mouse(mx, my)
                            if cell is not None and board[cell] is None:
                                board[cell] = turn
                                anim_cells[cell] = 1
                                w, combo = check_winner(board)
                                if w:
                                    win_combo = combo; winner = w
                                    scores["D" if w == "draw" else w] += 1
                                else:
                                    turn = "O" if turn == "X" else "X"
                                    if screen_mode == S_GAME_AI and turn == ai_sym:
                                        ai_delay = 40

        # ── AI turn ───────────────────────────────────────────────────────
        if screen_mode == S_GAME_AI and turn == ai_sym and not win_combo:
            if ai_delay > 0:
                ai_delay -= 1
            else:
                cell = ai_move(board, difficulty, ai_sym)
                if cell is not None:
                    board[cell] = ai_sym
                    anim_cells[cell] = 1
                    w, combo = check_winner(board)
                    if w:
                        win_combo = combo; winner = w
                        scores["D" if w == "draw" else w] += 1
                    else:
                        turn = player_sym

        # Animate pieces
        for k in list(anim_cells):
            if anim_cells[k] < 17:
                anim_cells[k] += 1

        # ── Draw ──────────────────────────────────────────────────────────
        if screen_mode == S_MENU:
            draw_menu()

        elif screen_mode == S_DIFFICULTY:
            draw_difficulty_screen()

        elif screen_mode == S_PICK_SIDE:
            draw_pick_side_screen()

        elif screen_mode in (S_GAME_PVP, S_GAME_AI):
            can_hover = not win_combo and (screen_mode == S_GAME_PVP or turn == player_sym)
            hover = cell_from_mouse(mx, my) if can_hover else None
            last_restart, last_menu = draw_game(
                board, win_combo, hover, scores, screen_mode, turn,
                anim_cells, player_sym, ai_sym, difficulty
            )

            # Winner banner
            if winner:
                ov = pygame.Surface((W, 62), pygame.SRCALPHA)
                ov.fill((0, 0, 0, 170))
                screen.blit(ov, (0, H//2 - 31))
                if winner == "draw":
                    msg, col = "It's a Draw!  =/", GREY
                elif screen_mode == S_GAME_AI and winner == ai_sym:
                    msg, col = "AI Wins!", O_COLOR if ai_sym == "O" else X_COLOR
                elif screen_mode == S_GAME_AI and winner == player_sym:
                    msg, col = "You Win!", X_COLOR if player_sym == "X" else O_COLOR
                else:
                    msg, col = (f"{winner} Wins!", X_COLOR if winner == "X" else O_COLOR)
                t = f_big.render(msg, True, col)
                blit_center(t, H//2 - t.get_height()//2)

        pygame.display.flip()


if __name__ == "__main__":
    main()
