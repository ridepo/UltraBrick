# UltraBrick

UltraBrick is a small chess engine written in Python. It speaks the UCI
protocol, so it can be used from any UCI-compatible chess GUI or tournament
manager.

- Evaluation: PeSTO's tapered piece-square tables (`PeSTO.py`).
- Search: negamax with alpha-beta pruning, MVV-LVA move ordering and
  iterative deepening, with mate-distance reporting.
- Search reporting: the `info` lines give the last depth searched for every
  move (`depth`). If the clock stops an iteration half way, that iteration is
  reported with `seldepth` (the depth reached for some of the moves only).
- Built on [python-chess](https://python-chess.readthedocs.io/).

## Requirements

- Python 3
- `python-chess` (developed and tested with 1.11.2): `pip install chess`

## Running

```
python UltraBrick.py
```

The engine reads UCI commands from standard input and writes to standard
output. In a GUI, add `python UltraBrick.py` (with the full path) as a UCI
engine.

Supported commands: `uci`, `isready`, `ucinewgame`, `position fen ...`,
`position startpos [moves ...]`, `go movetime <ms>`,
`go wtime <ms> btime <ms> [winc <ms> binc <ms>]`, `quit`.

## Tests

From the project directory:

```
python -m unittest discover -s tests -v
```

`tests/test_engine.py` also starts the published 0.2.0 engine, extracted from
the `0.2.0` git tag, so the tests need `git` and `tar` on the `PATH` and must
be run inside a clone of the repository (with its tags).

## License

GNU General Public License, version 3 or later. See `LICENSE`.

Copyright (C) 2024-2026 Riccardo De Ponti.
