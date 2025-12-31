import tkinter as tk
from tkinter import messagebox, simpledialog
import random
import time
from dataclasses import dataclass
from typing import List, Tuple, Set

# ----------------------------
# Config & Theming
# ----------------------------
NUM_COLORS = {
    1: "#1976D2",  # blue
    2: "#388E3C",  # green
    3: "#D32F2F",  # red
    4: "#7B1FA2",  # purple
    5: "#5D4037",  # brown
    6: "#0097A7",  # teal
    7: "#455A64",  # blue-grey
    8: "#9E9E9E",  # grey
}

LIGHT_CELL = "#ECEFF1"
DARK_CELL = "#CFD8DC"
HIDDEN_CELL = "#B0BEC5"
FLAG_COLOR = "#E53935"
MINE_COLOR = "#263238"
BG_COLOR = "#F5F7FA"
GRID_LINE = "#90A4AE"
TEXT_COLOR = "#263238"
HEADER_BG = "#FFFFFF"
ACCENT = "#00BCD4"

CELL_SIZE = 30
PADDING = 12
HEADER_HEIGHT = 60
FONT_FAMILY = "Segoe UI"

DIFFICULTIES = {
    "Easy": (9, 9, 10),
    "Medium": (16, 16, 40),
    "Hard": (30, 16, 99),  # classic Windows: width 30, height 16
}

@dataclass
class Cell:
    has_mine: bool = False
    is_revealed: bool = False
    is_flagged: bool = False
    neighbors: int = 0

class Minesweeper:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Minesweeper — Python/Tkinter")
        self.root.configure(bg=BG_COLOR)
        self.root.resizable(False, False)

        # State
        self.width = 9
        self.height = 9
        self.mines = 10
        self.first_click_done = False
        self.game_over = False
        self.start_time = None
        self.elapsed = 0
        self.timer_running = False
        self.revealed_count = 0
        self.flags_left = self.mines

        # UI: Header (status + controls)
        self.header = tk.Frame(self.root, bg=HEADER_BG, height=HEADER_HEIGHT)
        self.header.pack(fill=tk.X)

        self.difficulty_var = tk.StringVar(value="Easy")
        self.diff_menu = tk.OptionMenu(self.header, self.difficulty_var, *DIFFICULTIES.keys(), command=self._on_change_difficulty)
        self.diff_menu.configure(bg=HEADER_BG, highlightthickness=0)
        self.diff_menu.pack(side=tk.LEFT, padx=(PADDING, 6), pady=8)

        self.custom_btn = tk.Button(self.header, text="Custom…", command=self._ask_custom, bg=ACCENT, fg="white", bd=0, padx=10, pady=6)
        self.custom_btn.pack(side=tk.LEFT, padx=6, pady=8)

        self.reset_btn = tk.Button(self.header, text="🙂 New", command=self.new_game, bd=0, padx=10, pady=6)
        self.reset_btn.pack(side=tk.LEFT, padx=6, pady=8)

        self.mines_label = tk.Label(self.header, text="Mines: 10", bg=HEADER_BG, fg=TEXT_COLOR, font=(FONT_FAMILY, 12, "bold"))
        self.mines_label.pack(side=tk.RIGHT, padx=(6, PADDING))

        self.timer_label = tk.Label(self.header, text="00:00", bg=HEADER_BG, fg=TEXT_COLOR, font=(FONT_FAMILY, 12, "bold"))
        self.timer_label.pack(side=tk.RIGHT, padx=6)

        # Canvas for board
        self.canvas = tk.Canvas(self.root, bg=BG_COLOR, highlightthickness=0)
        self.canvas.pack(padx=PADDING, pady=(0, PADDING))

        # Bind mouse
        self.canvas.bind("<Button-1>", self.on_left_click)
        self.canvas.bind("<Button-3>", self.on_right_click)
        # Support chord on middle click (or Shift+Left as alternative)
        self.canvas.bind("<Button-2>", self.on_middle_click)
        self.canvas.bind("<Shift-Button-1>", self.on_middle_click)

        self._build_board(9, 9, 10)
        self._tick_timer()  # start UI timer loop

        # Menu bar (keyboard shortcuts)
        self.root.bind("<Control-n>", lambda e: self.new_game())
        self.root.bind("<Control-N>", lambda e: self.new_game())

    # ----------------------------
    # Game Setup
    # ----------------------------
    def _on_change_difficulty(self, *_):
        name = self.difficulty_var.get()
        w, h, m = DIFFICULTIES[name]
        self._build_board(w, h, m)

    def _ask_custom(self):
        try:
            w = simpledialog.askinteger("Custom Board", "Width (columns):", minvalue=5, maxvalue=60, parent=self.root)
            if w is None:
                return
            h = simpledialog.askinteger("Custom Board", "Height (rows):", minvalue=5, maxvalue=32, parent=self.root)
            if h is None:
                return
            max_mines = max(1, w * h - 9)
            m = simpledialog.askinteger("Custom Board", f"Mines (1 - {max_mines}):", minvalue=1, maxvalue=max_mines, parent=self.root)
            if m is None:
                return
            self.difficulty_var.set("Custom")
            self._build_board(w, h, m)
        except Exception as e:
            messagebox.showerror("Invalid input", str(e))

    def _build_board(self, width: int, height: int, mines: int):
        # Reset state
        self.width, self.height, self.mines = width, height, mines
        self.first_click_done = False
        self.game_over = False
        self.start_time = None
        self.elapsed = 0
        self.timer_running = False
        self.revealed_count = 0
        self.flags_left = self.mines

        # Grid of cells
        self.grid: List[List[Cell]] = [[Cell() for _ in range(self.width)] for _ in range(self.height)]

        # Resize canvas
        canvas_w = self.width * CELL_SIZE + 2
        canvas_h = self.height * CELL_SIZE + 2
        self.canvas.config(width=canvas_w, height=canvas_h)

        # Redraw
        self._draw_board()
        self._update_header()

    def new_game(self):
        if self.difficulty_var.get() in DIFFICULTIES:
            w, h, m = DIFFICULTIES[self.difficulty_var.get()]
        else:
            # keep current custom parameters
            w, h, m = self.width, self.height, self.mines
        self._build_board(w, h, m)

    # ----------------------------
    # Drawing
    # ----------------------------
    def _draw_board(self):
        self.canvas.delete("all")
        # Background & grid
        self.canvas.create_rectangle(0, 0, self.width * CELL_SIZE + 2, self.height * CELL_SIZE + 2, fill=BG_COLOR, outline=BG_COLOR)

        for r in range(self.height):
            for c in range(self.width):
                x1 = c * CELL_SIZE + 1
                y1 = r * CELL_SIZE + 1
                x2 = x1 + CELL_SIZE - 2
                y2 = y1 + CELL_SIZE - 2

                cell = self.grid[r][c]
                if cell.is_revealed:
                    fill = LIGHT_CELL if (r + c) % 2 == 0 else DARK_CELL
                else:
                    fill = HIDDEN_CELL

                self.canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=GRID_LINE, width=1)

                if cell.is_revealed and cell.has_mine:
                    self._draw_mine(c, r)
                elif cell.is_revealed and cell.neighbors > 0:
                    self._draw_number(c, r, cell.neighbors)
                elif not cell.is_revealed and cell.is_flagged:
                    self._draw_flag(c, r)

    def _draw_flag(self, c: int, r: int):
        cx = c * CELL_SIZE + CELL_SIZE // 2
        cy = r * CELL_SIZE + CELL_SIZE // 2
        size = CELL_SIZE // 3
        # flag pole
        self.canvas.create_line(cx, cy - size, cx, cy + size, fill=MINE_COLOR, width=2)
        # flag triangle
        self.canvas.create_polygon(cx, cy - size, cx + size, cy - size + 6, cx, cy - size + 12, fill=FLAG_COLOR, outline=FLAG_COLOR)
        # base
        self.canvas.create_rectangle(cx - 6, cy + size - 2, cx + 6, cy + size + 2, fill=MINE_COLOR, outline=MINE_COLOR)

    def _draw_mine(self, c: int, r: int):
        cx = c * CELL_SIZE + CELL_SIZE // 2
        cy = r * CELL_SIZE + CELL_SIZE // 2
        radius = CELL_SIZE // 4
        self.canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=MINE_COLOR, outline="white", width=1)
        # spikes
        for angle in range(0, 180, 20):
            dx = int(radius * 1.6 * (1 if angle % 40 == 0 else -1))
            self.canvas.create_line(cx - radius, cy, cx + radius, cy, fill=MINE_COLOR, width=2)
            self.canvas.create_line(cx, cy - radius, cx, cy + radius, fill=MINE_COLOR, width=2)

    def _draw_number(self, c: int, r: int, n: int):
        cx = c * CELL_SIZE + CELL_SIZE // 2
        cy = r * CELL_SIZE + CELL_SIZE // 2
        color = NUM_COLORS.get(n, TEXT_COLOR)
        self.canvas.create_text(cx, cy, text=str(n), fill=color, font=(FONT_FAMILY, int(CELL_SIZE * 0.5), "bold"))

    # ----------------------------
    # Helpers
    # ----------------------------
    def _neighbors(self, r: int, c: int) -> List[Tuple[int, int]]:
        res = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.height and 0 <= nc < self.width:
                    res.append((nr, nc))
        return res

    def _place_mines(self, safe_r: int, safe_c: int):
        # Avoid placing a mine on the first clicked cell
        spots = [(r, c) for r in range(self.height) for c in range(self.width) if not (r == safe_r and c == safe_c)]
        random.shuffle(spots)
        for r, c in spots[: self.mines]:
            self.grid[r][c].has_mine = True
        # Compute neighbor counts
        for r in range(self.height):
            for c in range(self.width):
                if self.grid[r][c].has_mine:
                    continue
                self.grid[r][c].neighbors = sum(1 for nr, nc in self._neighbors(r, c) if self.grid[nr][nc].has_mine)

    def _update_header(self):
        self.mines_label.config(text=f"Mines left: {self.flags_left}")
        mm = int(self.elapsed // 60)
        ss = int(self.elapsed % 60)
        self.timer_label.config(text=f"{mm:02d}:{ss:02d}")

    def _tick_timer(self):
        if self.timer_running and not self.game_over:
            self.elapsed = time.time() - self.start_time
            self._update_header()
        self.root.after(250, self._tick_timer)

    def _pos_from_event(self, event) -> Tuple[int, int]:
        c = event.x // CELL_SIZE
        r = event.y // CELL_SIZE
        return r, c

    # ----------------------------
    # Mouse Handlers
    # ----------------------------
    def on_left_click(self, event):
        if self.game_over:
            return
        r, c = self._pos_from_event(event)
        if not (0 <= r < self.height and 0 <= c < self.width):
            return
        cell = self.grid[r][c]
        if cell.is_flagged or cell.is_revealed:
            return

        if not self.first_click_done:
            self._place_mines(r, c)
            self.first_click_done = True
            self.start_time = time.time()
            self.timer_running = True

        if cell.has_mine:
            self._reveal_all_mines(trigger=(r, c))
            self._lose()
            return

        self._reveal(r, c)
        self._draw_board()
        self._check_win()

    def on_right_click(self, event):
        if self.game_over:
            return
        r, c = self._pos_from_event(event)
        if not (0 <= r < self.height and 0 <= c < self.width):
            return
        cell = self.grid[r][c]
        if cell.is_revealed:
            return
        # toggle flag
        if cell.is_flagged:
            cell.is_flagged = False
            self.flags_left += 1
        else:
            if self.flags_left <= 0:
                return
            cell.is_flagged = True
            self.flags_left -= 1
        self._update_header()
        self._draw_board()

    def on_middle_click(self, event):
        if self.game_over or not self.first_click_done:
            return
        r, c = self._pos_from_event(event)
        if not (0 <= r < self.height and 0 <= c < self.width):
            return
        cell = self.grid[r][c]
        if not cell.is_revealed or cell.neighbors == 0:
            return
        # chord: if flags around equal number, reveal the rest
        flags = sum(1 for nr, nc in self._neighbors(r, c) if self.grid[nr][nc].is_flagged)
        if flags == cell.neighbors:
            for nr, nc in self._neighbors(r, c):
                ncell = self.grid[nr][nc]
                if not ncell.is_flagged and not ncell.is_revealed:
                    if ncell.has_mine:
                        self._reveal_all_mines(trigger=(nr, nc))
                        self._lose()
                        return
                    self._reveal(nr, nc)
            self._draw_board()
            self._check_win()

    # ----------------------------
    # Reveal logic
    # ----------------------------
    def _reveal(self, r: int, c: int):
        stack = [(r, c)]
        while stack:
            rr, cc = stack.pop()
            cell = self.grid[rr][cc]
            if cell.is_revealed or cell.is_flagged:
                continue
            cell.is_revealed = True
            self.revealed_count += 1
            if not cell.has_mine and cell.neighbors == 0:
                for nr, nc in self._neighbors(rr, cc):
                    if not self.grid[nr][nc].is_revealed and not self.grid[nr][nc].is_flagged:
                        stack.append((nr, nc))

    def _reveal_all_mines(self, trigger: Tuple[int, int] = None):
        for r in range(self.height):
            for c in range(self.width):
                cell = self.grid[r][c]
                if cell.has_mine:
                    cell.is_revealed = True
        self._draw_board()
        # highlight the triggered mine with a red X
        if trigger:
            tr, tc = trigger
            x1 = tc * CELL_SIZE + 1
            y1 = tr * CELL_SIZE + 1
            x2 = x1 + CELL_SIZE - 2
            y2 = y1 + CELL_SIZE - 2
            self.canvas.create_line(x1+4, y1+4, x2-4, y2-4, fill=FLAG_COLOR, width=3)
            self.canvas.create_line(x1+4, y2-4, x2-4, y1+4, fill=FLAG_COLOR, width=3)

    def _check_win(self):
        total_cells = self.width * self.height
        if self.revealed_count == total_cells - self.mines and not self.game_over:
            self.game_over = True
            self.timer_running = False
            self.reset_btn.config(text="🎉 Win! New")
            messagebox.showinfo("Женденіз!", f"Time: {int(self.elapsed)} seconds\nDifficulty: {self.difficulty_var.get()}")

    def _lose(self):
        self.game_over = True
        self.timer_running = False
        self.reset_btn.config(text="💥 Кайтадан")
        messagebox.showerror("Boom!", "Женілдініз :(. Кайта корініз!")

# ----------------------------
# Run
# ----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = Minesweeper(root)
    root.mainloop()
