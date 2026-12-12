# Changelog

Releases before 0.3.0 are documented only in the annotated git tags
(`git tag -n`).

## 0.5.3 - 2026-12-12

### Fixed
- With only one legal move the engine is supposed to answer after about two
  seconds at most, but the cap did not work when no time limit was given:
  `go` alone, or `go infinite`, never ended. The cap is now applied in that
  case too. In a quiet position with a single legal move, `go` answers in
  about 3.5 seconds (the cap, plus the time to finish the iteration that is
  running).

### Changed
- `stop_time` is `None` when there is no time limit, instead of `0`.
  Searches with `movetime` or a clock are not affected.

### Added
- `TestTimeManagement.test_one_legal_move`: sends `go` without any limit to
  the engine in a quiet position with a single legal move and requires the
  move within 15 seconds, and a total time under 10 seconds. A position where
  the only move loses to mate in one would not do, because the engine leaves
  at once when every move is lost.
- `test_mate` also checks mate in 3 and mate in -3 (two positions each, one
  with White and one with Black to move), with a time limit for every
  position: 5 seconds up to mate in 2 and 60 seconds for mate in 3. The suite
  now has 27 tests.

## 0.5.2 - 2026-12-09

### Fixed
- The `depth` reported in the `info` lines was too high when the clock ran
  out in the middle of an iteration. The iteration that had been cut short
  was announced as completed, and the final `info score ... depth N` line
  overstated the depth as well. Now `depth` is the last depth searched for
  every move, and an iteration that did not finish is reported as
  `info depth N seldepth N+1 ...`, with `seldepth` being the depth that was
  reached only for some of the moves. The final `info score` line carries
  `seldepth` only in that case.
- When the engine stops because every move loses by force, the final
  `info score` line reported a depth one too low (`depth N-1`). It now
  reports the depth that was searched.
- With no time to search (for example `go wtime 0 btime 0`) the engine
  reported `score mate 0` although it had not searched at all. It now
  reports `score cp 0`. The move it answers with is unchanged.

### Changed
- `print_info` takes an optional `seldepth` argument.

### Added
- `TestDepthOutput`: replaces `is_running` with a stub that allows a given
  number of calls, so the search stops after an exact number of root moves,
  and checks the `info` lines. `test_full_depth` stops the search right after
  a complete iteration (no `seldepth`), `test_partial_depth` in the middle of
  an iteration, at several depths and in two positions (`seldepth` present,
  one ply above `depth`). The tests do not depend on the evaluation. The
  suite now has 26 tests.

## 0.5.1 - 2026-12-06

### Fixed
- `position fen <FEN> moves <m1> <m2> ...` made the engine crash. The tokens before `moves` are now the FEN and the ones after it are played on the board, in order. This is the form a UCI client sends to continue a game that did not start from the standard position.

### Changed
- The piece-square tables for Black are mirrored with
  `chess.square_mirror(square)` instead of `square ^ 56`.

### Added
- `TestUCI.test_fen_moves`: sends `position fen ... moves ...` to the engine
  over UCI (two `play()` calls on a non-standard starting position, with one
  and then two moves already played) and requires a legal move for the
  position that results. The suite now has 24 tests.

## 0.5.0 - 2026-12-06

### Added
- `go` understands `winc` and `binc` (increment, in milliseconds).
- Four tests for the time management (23 tests in all):
  - `test_calculate_time_ns`: the formula, including the cap and a nearly
    empty clock.
  - `test_search_depth_with_clock`: given a clock, the engine really
    searches, both as White and as Black.
  - `test_search_with_increment`: the side to move takes noticeably longer
    when it is given an increment.
  - `test_token_parsing`: `go btime ... wtime ...`, clocks in this order.

### Changed
- The `go` command is read token by token, in any order, instead of at fixed
  positions. A value that is not a number or is missing is
  ignored.

### Fixed
- `go btime <ms> wtime <ms>` (clocks in this order) made the engine search
  forever and never answer: the clocks were only read at fixed positions
  after `go`.

## 0.4.1 - 2026-11-29

### Fixed
- `go wtime 0 btime 0` (no time left on the clock) made the engine search
  forever and never answer. A clock value of `0` was treated like "no clock
  given". `wtime` and `btime` now start as `None`, so `0` means zero
  milliseconds left: the search stops at once and the engine answers with a
  move, as Stockfish does. `go` without any limit still searches without a
  time limit.

### Added
- `TestTimeManagement.test_zero_time`: sends `go wtime 0 btime 0` to the
  engine over UCI and requires a `bestmove` within 5 seconds. The suite now
  has 19 tests.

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
