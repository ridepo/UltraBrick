import io
import sys
import unittest
import unittest.mock
import os
import time
import chess
from chess import engine
import UltraBrick
import contextlib
import tempfile
import subprocess
import itertools


class TestBasicFunctions(unittest.TestCase):

    def test_format_eval_cp(self):
        self.assertEqual(UltraBrick.format_eval(engine.Cp(0)), 'cp 0')
        self.assertEqual(UltraBrick.format_eval(engine.Cp(10)), 'cp 10')
        self.assertEqual(UltraBrick.format_eval(engine.Cp(-10)), 'cp -10')

    def test_format_eval_mate(self):
        self.assertEqual(UltraBrick.format_eval(engine.Mate(0)), 'mate 0')
        self.assertEqual(UltraBrick.format_eval(engine.Mate(1)), 'mate 1')
        self.assertEqual(UltraBrick.format_eval(engine.Mate(-3)), 'mate -3')

    def test_infinities(self):
        self.assertLess(UltraBrick.NEGATIVE_INFINITY, UltraBrick.POSITIVE_INFINITY)
        self.assertLess(UltraBrick.NEGATIVE_INFINITY, engine.Cp(0))
        self.assertLess(UltraBrick.NEGATIVE_INFINITY, engine.Cp(-10))
        self.assertLess(UltraBrick.NEGATIVE_INFINITY, engine.Mate(-10))
        self.assertLess(engine.Cp(0), UltraBrick.POSITIVE_INFINITY)
        self.assertLess(engine.Cp(10), UltraBrick.POSITIVE_INFINITY)
        self.assertLess(engine.Mate(10), UltraBrick.POSITIVE_INFINITY)


class TestPositionEval(unittest.TestCase):

    def setUp(self) -> None:
        self.ultrabrick = UltraBrick.UltraBrick()

    def test_checkmate(self):
        self.ultrabrick.set_fen('7k/6Q1/6K1/8/8/8/8/8 b - - 0 1')
        self.assertEqual(self.ultrabrick.position_eval(), engine.Mate(-1))

    def test_stalemate(self):
        self.ultrabrick.set_fen('7k/5Q2/8/8/8/8/8/4K3 b - - 0 1')
        self.assertEqual(self.ultrabrick.position_eval(), engine.Cp(0))

    def test_mirror(self):
        self.ultrabrick.set_fen('8/8/7K/2B5/2N2k2/8/4R3/8 w - - 0 1')
        temp_eval = self.ultrabrick.position_eval()
        self.ultrabrick.board = self.ultrabrick.board.mirror()
        self.assertEqual(self.ultrabrick.position_eval(), temp_eval)


class TestSearchEval(unittest.TestCase):

    def setUp(self) -> None:
        self.ultrabrick = UltraBrick.UltraBrick()

    def search_score(self, fen):
        result = ''
        results_number = 0
        self.ultrabrick.set_fen(fen)
        with contextlib.redirect_stdout(io.StringIO()) as f:
            self.ultrabrick.negamax_root(500, 0, 0)
            s = f.getvalue()
        for line in s.splitlines():
            if line.startswith('info score '):
                results_number += 1
                line_split = line.split(" ")
                result = line_split[2] + " " + line_split[3]
        return result, results_number

    def test_checkmate(self):
        result, results_number = self.search_score('8/8/8/6NK/2B5/2Q5/k7/8 b - - 0 1')
        self.assertEqual(results_number, 1)
        self.assertEqual(result, "mate -2")

        result, results_number = self.search_score('8/6qr/4K3/8/8/6b1/8/2k5 b - - 0 1')
        self.assertEqual(results_number, 1)
        self.assertEqual(result, "mate 1")


class TestSearchDepthEval(unittest.TestCase):

    def setUp(self) -> None:
        self.ultrabrick = UltraBrick.UltraBrick()

    def search_depth_score(self, fen, depth):
        alpha = UltraBrick.NEGATIVE_INFINITY
        beta = UltraBrick.POSITIVE_INFINITY
        self.ultrabrick.set_fen(fen)
        result = self.ultrabrick.negamax(depth=depth, alpha=alpha, beta=beta)
        return result

    def test_kiwipete(self):
        result = self.search_depth_score('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - ',3)
        self.assertEqual(result, engine.Cp(415))
        self.assertLess(self.ultrabrick.nodes, 9000)

    def test_italian(self):
        result = self.search_depth_score('r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5',3)
        self.assertEqual(result, engine.Cp(149))
        self.assertLess(self.ultrabrick.nodes, 5000)


class TestUCI(unittest.TestCase):

    def setUp(self) -> None:
        test_dir = os.path.dirname(os.path.abspath(__file__))
        engine_path = os.path.join(test_dir, '..', 'UltraBrick.py')
        self.ultrabrick = engine.SimpleEngine.popen_uci([sys.executable, engine_path])

    def tearDown(self) -> None:
        self.ultrabrick.quit()

    def test_name(self):
        self.assertEqual(self.ultrabrick.id["name"], "UltraBrick")

    def test_legal_move(self):
        board = chess.Board()
        result = self.ultrabrick.play(board, chess.engine.Limit(time=0.5)).move
        self.assertIn(result, board.legal_moves)

    def test_one_legal_move(self):
        board = chess.Board('7k/8/6K1/6Q1/8/8/8/8 b - - 0 1')
        result = self.ultrabrick.play(board, chess.engine.Limit(time=0.5)).move
        self.assertEqual(result, chess.Move.from_uci('h8g8'))

    def test_no_legal_move(self):
        board = chess.Board('7k/6Q1/6K1/8/8/8/8/8 b - - 0 1')
        result = self.ultrabrick.play(board, chess.engine.Limit(time=0.5)).move
        self.assertIsNone(result)

    def test_best_legal_move(self):
        board = chess.Board('8/6qr/4K3/8/8/6b1/8/2k5 b - - 0 1')
        result = self.ultrabrick.play(board, chess.engine.Limit(time=0.5)).move
        if result is None:
            self.fail("the engine returned no move")
        board.push(result)
        self.assertTrue(board.is_checkmate())

    def test_fen_moves(self):
        board = chess.Board('4k3/8/8/8/8/8/4P3/4K3 w - - 0 1')
        board.push(chess.Move.from_uci('e2e4'))
        try:
            result = self.ultrabrick.play(board, chess.engine.Limit(time=0.5)).move
        except chess.engine.EngineTerminatedError:
            self.fail("Moves not parsed correctly")
        self.assertIn(result, board.legal_moves)
        board.push(chess.Move.from_uci('e8d7'))
        try:
            result = self.ultrabrick.play(board, chess.engine.Limit(time=0.5)).move
        except chess.engine.EngineTerminatedError:
            self.fail("Moves not parsed correctly")
        self.assertIn(result, board.legal_moves)

    def test_mate(self):
        mates =[
            ('1rb5/4r3/3p1npb/3kp1P1/1P3P1P/5nR1/2Q1BK2/bN4NR w - - 0 1', 1, 5),
            ('8/6qr/4K3/8/8/6b1/8/2k5 b - - 0 1', 1, 5),
            ('2r3k1/p4p2/3Rp2p/1p2Pqp1/6K1/1P4P1/P3Q2P/8 w - - 3 3', -1, 5),
            ('r1bq2r1/b4pk1/p1pp1p1Q/1p2pP2/1P2P1PB/3P4/1PP3P1/R3K2R b - - 1 1', -1, 5),
            ('8/1N2N3/2r5/3qp2R/QP2kp1K/5R2/6B1/6B1 w - - 0 1', 2, 5),
            ('2r3k1/p4p2/3Rp1qp/1p2P1pK/8/1P4P1/P3Q2P/8 w - - 1 2', -2, 5),
            ('r1b3kr/ppp1Bp1p/1b6/n2P4/2p3q1/2Q2N2/P4PPP/RN2R1K1 w - - 1 0', 3, 60),
            ('r2n1rk1/1ppb2pp/1p1p4/3Ppq1n/2B3P1/2P4P/PP1N1P1K/R2Q1RN1 b - - 0 1', 3, 60),
            ('8/1k6/5b2/2q5/8/2rK4/8/8 w - - 0 1', -3, 60),
            ('2N5/8/1K6/8/k7/3R4/8/8 b - - 0 1', -3, 60)
        ]
        for fen, moves_to_mate, move_time in mates:
            with self.subTest(fen=fen):
                board = chess.Board(fen)
                result = self.ultrabrick.play(board, info=chess.engine.INFO_SCORE, limit=chess.engine.Limit(time=move_time))
                self.assertEqual(result.info['score'].relative, chess.engine.Mate(moves_to_mate))

    def test_time_limit(self):
        board = chess.Board()
        start_time = time.perf_counter()
        self.ultrabrick.play(board, chess.engine.Limit(time=1))
        durata = time.perf_counter() - start_time
        self.assertLess(durata, 3)

    def test_positions_in_a_row(self):
        positions = [
            'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
            'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3',
            '8/8/8/8/8/8/8/K6k w - - 0 1',
            'rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3',
            'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',
            '8/8/8/8/8/8/8/K6k b - - 0 1',
            'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
        ]
        for fen in positions:
            with self.subTest(fen=fen):
                board = chess.Board(fen)
                result = self.ultrabrick.play(board, chess.engine.Limit(time=0.5))
                if board.legal_moves.count() == 0:
                    self.assertIsNone(result.move)
                else:
                    self.assertIn(result.move, board.legal_moves)


class TestAgainstPublished(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory('testdir')
        test_dir = os.path.dirname(os.path.abspath(__file__))
        archive = subprocess.run(["git", "archive", "0.2.0"], stdout=subprocess.PIPE, check=True, cwd=os.path.join(test_dir, '..'))
        subprocess.run(["tar", "-x", "-C", cls.t.name], input=archive.stdout, check=True)
        engine_path = os.path.join(cls.t.name, 'UltraBrick.py')
        cls.ultrabrick_published = engine.SimpleEngine.popen_uci([sys.executable, engine_path])

    @classmethod
    def tearDownClass(cls):
        cls.ultrabrick_published.quit()
        cls.t.cleanup()

    def test_extracted_files(self):
        self.assertTrue(os.path.exists(os.path.join(self.t.name, 'UltraBrick.py')))
        self.assertTrue(os.path.exists(os.path.join(self.t.name, 'PeSTO.py')))

    def test_legal_move(self):
        board = chess.Board()
        result = self.ultrabrick_published.play(board, chess.engine.Limit(time=0.5)).move
        self.assertIn(result, board.legal_moves)


class TestTimeManagement(unittest.TestCase):

    def setUp(self) -> None:
        test_dir = os.path.dirname(os.path.abspath(__file__))
        self.engine_path = os.path.join(test_dir, '..', 'UltraBrick.py')

    def test_zero_time(self):
        try:
           result = subprocess.run([sys.executable, self.engine_path], input="position startpos\ngo wtime 0 btime 0\nquit", capture_output=True, text=True, timeout=5).stdout
        except subprocess.TimeoutExpired:
            self.fail("the engine returned no move")
        self.assertIn("bestmove", result, "no bestmove")

    def test_token_parsing(self):
        try:
           result = subprocess.run([sys.executable, self.engine_path], input="position startpos\ngo btime 0 wtime 0\nquit", capture_output=True, text=True, timeout=5).stdout
        except subprocess.TimeoutExpired:
            self.fail("the engine returned no move")
        self.assertIn("bestmove", result, "no bestmove")

    def test_search_depth_with_clock(self):
        positions = [
            'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - ',
            'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R b KQkq - '
        ]
        for fen in positions:
            with self.subTest(fen=fen):
                result = subprocess.run([sys.executable, self.engine_path], input=f"position fen {fen}\ngo btime 6000 wtime 6000\nquit", capture_output=True, text=True, timeout=10).stdout
                self.assertIn("info depth 3", result, "no real search")

    def test_search_with_increment(self):
        positions = [
            'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - ',
            'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R b KQkq - '
        ]
        for fen in positions:
            with self.subTest(fen=fen):
                test_board = chess.Board(fen=fen)
                if test_board.turn == chess.WHITE:
                    winc = 6000
                    binc = 0
                else:
                    winc = 0
                    binc = 6000
                start_time = time.perf_counter()
                result_increment = subprocess.run([sys.executable, self.engine_path],
                                         input=f"position fen {fen}\ngo btime 6000 wtime 6000 winc {winc} binc {binc}\nquit",
                                         capture_output=True, text=True, timeout=10).stdout
                elapsed_time_increment = time.perf_counter() - start_time
                start_time = time.perf_counter()
                result_no_increment = subprocess.run([sys.executable, self.engine_path],
                                        input=f"position fen {fen}\ngo btime 6000 wtime 6000\nquit",
                                        capture_output=True, text=True, timeout=10).stdout
                elapsed_time_no_increment = time.perf_counter() - start_time
                self.assertIn("info depth 3", result_increment, "no real search")
                self.assertIn("info depth 3", result_no_increment, "no real search")
                self.assertLess(float(elapsed_time_no_increment+0.1), elapsed_time_increment)

    def test_one_legal_move(self):
        fen='3rkbr1/pppb1pp1/2np3n/4p2p/P1Q1P1B1/4R3/1PPP1qPP/1NB2KNR w - - 0 16'
        start_time = time.perf_counter()
        try:
            result = subprocess.run([sys.executable, self.engine_path], input=f"position fen {fen}\ngo\nquit",
                                          capture_output=True, text=True, timeout=15).stdout
        except subprocess.TimeoutExpired:
            self.fail("no answer within 15 s")
        elapsed_time = time.perf_counter() - start_time
        self.assertLess(float(elapsed_time), 10)
        self.assertIn("bestmove f1f2", result)

    def test_calculate_time_ns(self):
        self.assertAlmostEqual(UltraBrick.calculate_time_ns(60000,0), 2700000000, delta=0.1)
        self.assertAlmostEqual(UltraBrick.calculate_time_ns(60000, 1000), 2900000000, delta=0.1)
        self.assertAlmostEqual(UltraBrick.calculate_time_ns(1000, 10000000000), 80000000, delta=0.1)
        self.assertLess(UltraBrick.calculate_time_ns(100, 0), 0)


class TestDepthOutput(unittest.TestCase):

    def setUp(self) -> None:
        self.ultrabrick = UltraBrick.UltraBrick()

    def run_search(self, position="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR", iterations=1, extra_calls=0):
        self.ultrabrick.set_fen(position)
        root_moves = self.ultrabrick.board.legal_moves.count()
        side_effect = itertools.chain([True] * (iterations * (root_moves + 1) + extra_calls), itertools.repeat(False))
        with unittest.mock.patch.object(self.ultrabrick, "is_running", side_effect=side_effect):
            with contextlib.redirect_stdout(io.StringIO()) as f:
                self.ultrabrick.negamax_root(100000, 0, 0)
                return f.getvalue()

    def test_partial_depth(self):
        tests = [('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR', 0, 1),
                 ('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR', 0, 2),
                 ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -', 0, 2),
                 ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -', 1, 3),
                 ('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR', 1, 1),
                 ('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR', 1, 2),
                 ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -', 2, 2),
                 ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -', 3, 3)]
        for position, iterations, extra_calls in tests:
            with self.subTest(position=position, iterations=iterations, extra_calls=extra_calls):
                result = self.run_search(position=position, iterations=iterations, extra_calls=extra_calls)
                penultimate_line = result.splitlines()[-2]
                last_line = result.splitlines()[-1]
                self.assertRegex(penultimate_line, rf"^info depth {iterations} seldepth {iterations+1} nodes")
                self.assertRegex(last_line, rf"^info score (cp|mate) -?\d+ depth {iterations} seldepth {iterations+1}$")

    def test_full_depth(self):
        tests = [('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR', 0, 0),
                 ('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR', 1, 0),
                 ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -', 2, 0),
                 ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq -', 3, 0)]
        for position, iterations, extra_calls in tests:
            with self.subTest(position=position, iterations=iterations, extra_calls=extra_calls):
                result = self.run_search(position=position, iterations=iterations, extra_calls=extra_calls)
                lines = result.splitlines()
                if len(lines) > 1:
                    self.assertRegex(lines[-2], rf"^info depth {iterations} nodes")
                self.assertRegex(lines[-1], rf"^info score (cp|mate) -?\d+ depth {iterations}$")
