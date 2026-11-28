# Changelog

Releases before 0.3.0 are documented only in the annotated git tags
(`git tag -n`).

## 0.4.0 - 2026-11-28

### Added
- Move ordering (MVV-LVA, Most Valuable Victim / Least Valuable Attacker), in
  the search and in the first iteration at the root. Captures are tried before
  quiet moves, ordered by the value of the captured piece (highest first) and,
  among equal victims, by the value of the capturing piece (lowest first, the
  king last). En passant is handled. Search values are unchanged; only the
  number of nodes needed to compute them drops. Fixed-depth searches
  (nodes before -> after, same evaluation):
  - Kiwipete, depth 3: 18,754 -> 2,259; depth 4: 376,879 -> 6,495
  - Opening position after 1.e4 e5 2.Nf3 Nc6 3.Bc4 Bc5 4.Nc3 Nf6 (FEN
    `r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5`),
    depth 3: 5,898 -> 3,819; depth 4: 56,628 -> 13,300
  - Starting position, depth 4: 4,717 -> 4,475 (almost no captures to order)

  In 3 seconds the engine completed one more ply on Kiwipete and on that
  opening position (depth 5 instead of 4); the starting position stayed at 5.
- Tests for the search at a fixed depth (`TestSearchDepthEval`): the
  evaluation of two positions must not change, and Kiwipete at depth 3 must
  need fewer than 9,000 nodes (18,754 without move ordering). The suite now
  has 18 tests.

### Changed
- The legal moves of a node are generated once, as a list, and only for nodes
  that are searched further. Before, `legal_moves.count()` and the following
  loop generated them twice. Leaf nodes generate nothing, as before.

## 0.3.0 - 2026-11-28

### Fixed
- When the engine is being mated, the reported distance is now exact. On the
  test positions 0.2.0 reported `mate -3` and `mate -6` where the real
  distance is `mate -1`, and `mate -3` where it is `mate -2`.
- The root search no longer replaces its move list with an empty list when
  time runs out before any root move of an iteration has been evaluated.

### Added
- The root search stops as soon as the best move is the shortest mate the
  opponent can deliver, instead of deepening further.
- Automated tests in `tests/test_engine.py` (16 tests, `unittest`): pure
  functions, static evaluation, mate scores, the UCI protocol, the time limit,
  and a smoke test of the published 0.2.0 engine.

### Changed
- Evaluations are `chess.engine.Cp` / `chess.engine.Mate` values instead of
  `[kind, value]` lists. The helper functions that handled those lists
  (`is_better_eval`, `max_eval`, `min_eval`, `negate_eval`, ...) are gone;
  plain comparison operators and unary minus are used instead.
- The `Engine` class is now called `UltraBrick`.
- The UCI loop lives in `main()` behind an `if __name__ == "__main__"` guard,
  so the module can be imported (by the tests) without starting the loop.
