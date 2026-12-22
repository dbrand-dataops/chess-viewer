#!/usr/bin/env python3
"""
Chess game viewer.

Run:
    .venv/bin/python chess_viewer.py                 opens DEFAULT_GAME
    .venv/bin/python chess_viewer.py my_game.txt     opens another game, from
                                                     the games folder or a path

First time setup, in this folder:
    sudo apt install python3-tk python3-venv
    python3 -m venv --system-site-packages .venv
    .venv/bin/pip install chess

Adding games: put a .txt or .pgn file of standard notation in the games folder.
Header lines such as [White "Name"] are optional, and one file may hold many
games. Moves may use letters (Nf6) or chess symbols (♘f6).

Copyright (C) 2026 David Brand
Licence: GNU General Public License, version 3 or later. See LICENSE.
"""

import io
import re
import sys
import tkinter as tk
from pathlib import Path

import chess
import chess.pgn

# ---------------------------------------------------------------- settings
GAMES_FOLDER = Path(__file__).resolve().parent / "games"
DEFAULT_GAME = "alekhine_scandinavian.txt"      # change this to change the game
FILE_TYPES = {".txt", ".pgn"}

KEYS = {
    "<Right>": "forward",
    "<Left>": "back",
    "<Up>": "reset",
    "<Down>": "quit",
    "<End>": "to_end",
    "<Key-o>": "open_picker",
    "<Key-f>": "flip",
}

SQUARE = 72                 # board square size in pixels
MARGIN = 26                 # room for the a to h and 1 to 8 labels
LIGHT, DARK = "#ecdcbc", "#a9805b"
LIGHT_MOVED, DARK_MOVED = "#e6d36a", "#c4a63c"
CHECK = "#d9534f"
BACKGROUND, PANEL, TEXT, MUTED = "#262626", "#303030", "#eeeeee", "#a8a8a8"
PIECE_FONT = "DejaVu Sans"

# The solid glyphs are used for both sides and coloured by the program.
GLYPHS = {"k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟"}
FIGURINES = str.maketrans("♔♕♖♗♘♚♛♜♝♞", "KQRBNKQRBN", "♙♟\ufe0e\ufe0f")


# ----------------------------------------------------------- reading games
class Game:
    """One game, with every position worked out in advance."""

    def __init__(self, pgn_game, source):
        self.source = source
        self.headers = pgn_game.headers
        self.errors = [str(error) for error in pgn_game.errors]
        board = pgn_game.board()
        self.positions = [board.copy()]     # positions[n] is after n half moves
        self.labels = []                    # labels[n] is the text of move n
        for move in pgn_game.mainline_moves():
            self.labels.append((board.fullmove_number, board.turn, board.san(move)))
            board.push(move)
            self.positions.append(board.copy())

    @property
    def title(self):
        known = lambda key: self.headers.get(key, "?").strip(" ?.")
        event, white, black = known("Event"), known("White"), known("Black")
        players = f"{white or 'White'} v {black or 'Black'}"
        if (white, black) in {("", ""), ("White", "Black")}:
            return event or self.source.stem.replace("_", " ")
        return f"{players} ({event})" if event else players

    @property
    def date(self):
        """The date as 2026.12.03, or nothing if the file does not give one."""
        date = self.headers.get("Date", "")
        return "" if "?" in date else date


def read_games(path):
    """Return every game found in a text file."""
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    text = text.translate(FIGURINES)
    # Remove the space some websites leave after a piece symbol: "N f6".
    text = re.sub(r"(?<![\w\"])([KQRBN]) (?=[a-h1-8x])", r"\1", text)
    stream, games = io.StringIO(text), []
    while (pgn_game := chess.pgn.read_game(stream)) is not None:
        game = Game(pgn_game, Path(path))
        if game.labels or game.errors:
            games.append(game)
    return games


def read_folder(folder):
    """Return every game in the folder, and a list of files that failed."""
    games, failed = [], []
    if folder.is_dir():
        for path in sorted(folder.rglob("*")):
            if path.suffix.lower() in FILE_TYPES:
                try:
                    found = read_games(path)
                except (OSError, ValueError):
                    found = []
                games.extend(found)
                if not found:
                    failed.append(path.name)
    return games, failed


# ------------------------------------------------------------------ window
class Viewer:
    def __init__(self, root):
        self.root = root
        self.game, self.index, self.flipped = None, 0, False
        root.title("Chess viewer")
        root.configure(bg=BACKGROUND, padx=14, pady=12)
        root.resizable(False, False)

        self.title = tk.Label(root, bg=BACKGROUND, fg=TEXT, anchor="w",
                              font=("TkDefaultFont", 14, "bold"))
        self.title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        size = SQUARE * 8 + MARGIN
        self.canvas = tk.Canvas(root, width=size, height=size, bg=BACKGROUND,
                                highlightthickness=0)
        self.canvas.grid(row=1, column=0)

        self.moves = tk.Text(root, width=25, height=10, bg=PANEL, fg=TEXT, bd=0,
                             padx=12, pady=10, cursor="arrow", takefocus=0,
                             highlightthickness=0, font=("TkDefaultFont", 12),
                             tabs=(44, 124))
        self.moves.grid(row=1, column=1, sticky="ns", padx=(14, 0), pady=(0, MARGIN))
        self.moves.tag_configure("current", background=LIGHT_MOVED, foreground="#1d1d1d")
        self.moves.tag_configure("number", foreground=MUTED)

        self.status = tk.Label(root, bg=BACKGROUND, fg=TEXT, anchor="w",
                               justify="left", wraplength=size,
                               font=("TkDefaultFont", 11))
        self.status.grid(row=2, column=0, columnspan=2, sticky="w")

        bar = tk.Frame(root, bg=BACKGROUND)
        bar.grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        for text, action in (("◀ Back", "back"), ("Forward ▶", "forward"),
                             ("▲ Reset", "reset"), ("▼ Quit", "quit"),
                             ("Open game (O)", "open_picker"), ("Flip (F)", "flip")):
            tk.Button(bar, text=text, command=getattr(self, action), takefocus=0,
                      bg="#444444", fg=TEXT, activebackground="#5a5a5a",
                      activeforeground=TEXT, relief="flat", padx=10, pady=5,
                      highlightthickness=0).pack(side="left", padx=(0, 6))

        for key, action in KEYS.items():
            self.canvas.bind(key, lambda event, name=action: getattr(self, name)())
        self.canvas.focus_set()

    # ---- actions, named in KEYS
    def forward(self):
        self.go_to(self.index + 1)

    def back(self):
        self.go_to(self.index - 1)

    def reset(self):
        self.go_to(0)

    def to_end(self):
        self.go_to(len(self.game.labels) if self.game else 0)

    def quit(self):
        self.root.destroy()

    def flip(self):
        self.flipped = not self.flipped
        self.draw_board()

    def open_picker(self):
        Picker(self)

    # ---- state
    def load(self, game):
        self.game = game
        self.title.config(text=game.title)
        self.write_moves()
        self.go_to(0)

    def go_to(self, index):
        if self.game:
            self.index = max(0, min(index, len(self.game.labels)))
            self.draw_board()
            self.show_status()

    # ---- drawing
    def corner(self, square):
        column, row = chess.square_file(square), 7 - chess.square_rank(square)
        if self.flipped:
            column, row = 7 - column, 7 - row
        return MARGIN + column * SQUARE, row * SQUARE

    def draw_board(self):
        board = self.game.positions[self.index] if self.game else chess.Board()
        last = board.peek() if board.move_stack else None
        moved = {last.from_square, last.to_square} if last else set()
        checked = board.king(board.turn) if board.is_check() else None
        half = SQUARE // 2
        self.canvas.delete("all")
        for square in chess.SQUARES:
            x, y = self.corner(square)
            is_light = (chess.square_file(square) + chess.square_rank(square)) % 2
            colour = LIGHT if is_light else DARK
            if square in moved:
                colour = LIGHT_MOVED if is_light else DARK_MOVED
            if square == checked:
                colour = CHECK
            self.canvas.create_rectangle(x, y, x + SQUARE, y + SQUARE,
                                         fill=colour, width=0)
            piece = board.piece_at(square)
            if piece:
                self.draw_piece(piece, x + half, y + half)
        for n in range(8):
            shown = 7 - n if self.flipped else n
            self.canvas.create_text(MARGIN + n * SQUARE + half, SQUARE * 8 + MARGIN // 2,
                                    text="abcdefgh"[shown], fill=MUTED)
            self.canvas.create_text(MARGIN // 2, n * SQUARE + half,
                                    text=str(8 - shown), fill=MUTED)

    def draw_piece(self, piece, x, y):
        fill, edge = ("#ffffff", "#1a1a1a") if piece.color else ("#1a1a1a", "#d8d8d8")
        glyph = GLYPHS[piece.symbol().lower()]
        font = (PIECE_FONT, -int(SQUARE * 0.8))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                self.canvas.create_text(x + dx, y + dy, text=glyph, font=font, fill=edge)
        self.canvas.create_text(x, y, text=glyph, font=font, fill=fill)

    def write_moves(self):
        box = self.moves
        box.config(state="normal")
        for tag in box.tag_names():
            if tag.startswith("move"):
                box.tag_delete(tag)
        box.delete("1.0", "end")
        for n, (number, turn, san) in enumerate(self.game.labels, start=1):
            if turn == chess.WHITE:
                box.insert("end", f"{number}.\t", "number")
            elif n == 1:
                box.insert("end", f"{number}.\t...\t", "number")
            tag = f"move{n}"
            box.insert("end", san, tag)
            box.insert("end", "\t" if turn == chess.WHITE else "\n")
            box.tag_bind(tag, "<Button-1>", lambda event, i=n: self.go_to(i))
        box.config(state="disabled")

    def show_status(self):
        board, total = self.game.positions[self.index], len(self.game.labels)
        if self.index == 0:
            text = f"Start position, {total} half moves to play"
        else:
            number, turn, san = self.game.labels[self.index - 1]
            text = f"{number}{'.' if turn else '...'} {san}   ({self.index} of {total})"
        if board.is_checkmate():
            text += "   Checkmate"
        elif board.is_stalemate():
            text += "   Stalemate"
        elif board.is_check():
            text += "   Check"
        if self.index == total:
            text += f"   Result: {self.game.headers.get('Result', '*')}"
        if self.game.errors:
            text += f"\nMoves stop early, error in the file: {self.game.errors[0]}"
        self.status.config(text=text, fg=CHECK if self.game.errors else TEXT)

        self.moves.tag_remove("current", "1.0", "end")
        where = self.moves.tag_ranges(f"move{self.index}")
        if where:
            self.moves.tag_add("current", *where)
            self.moves.see(where[0])
        else:
            self.moves.see("1.0")


class Picker:
    """Window listing every game in the folder. Type to filter."""

    def __init__(self, viewer):
        self.viewer = viewer
        self.games, failed = read_folder(GAMES_FOLDER)
        self.window = window = tk.Toplevel(viewer.root, bg=BACKGROUND, padx=12, pady=12)
        window.title("Open a game")
        window.transient(viewer.root)

        self.query = tk.StringVar()
        entry = tk.Entry(window, textvariable=self.query, bg=PANEL, fg=TEXT,
                         insertbackground=TEXT, relief="flat", font=("TkDefaultFont", 12))
        entry.pack(fill="x", ipady=5)
        self.list = tk.Listbox(window, width=84, height=16, bg=PANEL, fg=TEXT, bd=0,
                               highlightthickness=0, selectbackground=LIGHT_MOVED,
                               selectforeground="#1d1d1d", activestyle="none",
                               exportselection=False, font=("TkDefaultFont", 11))
        self.list.pack(fill="both", expand=True, pady=8)
        note = f"Folder: {GAMES_FOLDER}\nType to filter, up and down to choose, Enter to open, Esc to cancel"
        if failed:
            note += "\nNo game found in: " + ", ".join(failed)
        tk.Label(window, text=note, bg=BACKGROUND, fg=MUTED, justify="left",
                 wraplength=660).pack(anchor="w")

        self.query.trace_add("write", lambda *args: self.refresh())
        entry.bind("<Down>", lambda event: self.step(1))
        entry.bind("<Up>", lambda event: self.step(-1))
        window.bind("<Return>", lambda event: self.choose())
        window.bind("<Escape>", lambda event: self.close())
        self.list.bind("<Double-Button-1>", lambda event: self.choose())
        window.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()
        window.wait_visibility()
        window.grab_set()
        entry.focus_set()

    def refresh(self):
        words = self.query.get().lower().split()
        self.shown, rows = [], []
        for game in self.games:
            row = "   ".join(filter(None, (
                game.title, game.headers.get("Result", "*"), game.date,
                f"[{game.source.name}]")))
            if all(word in row.lower() for word in words):
                self.shown.append(game)
                rows.append(row)
        self.list.delete(0, "end")
        self.list.insert("end", *rows)
        self.select(0)

    def select(self, row):
        self.list.selection_clear(0, "end")
        self.list.selection_set(row)
        self.list.see(row)

    def step(self, change):
        if self.shown:
            row = (self.list.curselection() or (0,))[0] + change
            self.select(max(0, min(row, len(self.shown) - 1)))

    def choose(self):
        chosen = self.list.curselection()
        if chosen:
            game = self.shown[chosen[0]]
            self.close()
            self.viewer.load(game)

    def close(self):
        self.window.destroy()
        self.viewer.canvas.focus_set()


def main():
    wanted = Path(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_GAME)
    path = wanted if wanted.is_file() else GAMES_FOLDER / wanted
    root = tk.Tk()
    viewer = Viewer(root)
    viewer.draw_board()
    games = read_games(path) if path.is_file() else []
    if games:
        viewer.load(games[0])
    else:
        viewer.status.config(text=f"No game found in {path}. Press O to choose one.")
    root.mainloop()


if __name__ == "__main__":
    main()
