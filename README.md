# Chess viewer

A small desktop program for Linux that plays through chess games stored as text files.

![The viewer partway through a game](docs/screenshot.png)

## Setup

For Ubuntu and Linux Mint:

```
sudo apt install python3-tk python3-venv
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
```

## Run

```
.venv/bin/python chess_viewer.py
.venv/bin/python chess_viewer.py morphy_opera_game.txt
```

The first command opens the default game. The second opens a named file from the `games` folder, and a full path works too.

## Controls

| Key | Action |
|---|---|
| Right | Next move |
| Left | Previous move |
| Up | Reset to the start |
| Down | Quit |
| End | Jump to the final position |
| O | Open a game from the folder |
| F | Flip the board |

Clicking a move in the list jumps to that position.

## Adding games

Put `.txt` or `.pgn` files in standard notation into `games`. Subfolders are searched too, and one file can hold many games. Headers are optional:

```
[White "Name"]
[Black "Name"]
[Result "1-0"]

1. e4 e5 2. Nf3 Nc6 1-0
```

Moves can use letters (`Nf6`) or chess symbols (`♘f6`). If a file contains an illegal move, the game loads up to that point and the error is shown.

## Settings

The default game, games folder, key bindings, colours and board size are at the top of `chess_viewer.py`.

## Licence

Copyright (C) 2026 David Brand. Released under the GNU General Public License, version 3 or later. See [LICENSE](LICENSE).
