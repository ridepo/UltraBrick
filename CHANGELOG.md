# Changelog

Releases before 0.3.0 are documented only in the annotated git tags
(`git tag -n`).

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
