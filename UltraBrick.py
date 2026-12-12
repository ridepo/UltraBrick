#!/usr/bin/env python3
# Copyright (C) <2024-2026>  <Riccardo De Ponti>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
import copy
import time

import chess
from chess import engine
import PeSTO

POSITIVE_INFINITY = engine.MateGiven
NEGATIVE_INFINITY = engine.Mate(0)

def format_eval(evaluation):
    if evaluation.is_mate():
        return "mate " + str(evaluation.mate())
    else:
        return "cp " + str(evaluation.score())

def sort_moves(m_list):
    return sorted(m_list, reverse=True, key=lambda x: x[1])

MVV_LVA_VALUE = {chess.PAWN: 1, chess.KNIGHT: 3.1, chess.BISHOP: 3.2, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 10}

def mvv_lva_eval(board, move):
    if not board.is_capture(move):
        return 0
    if board.is_en_passant(move):
        victim = chess.PAWN
    else:
        victim = board.piece_type_at(move.to_square)
    attacker = board.piece_type_at(move.from_square)
    return MVV_LVA_VALUE[victim] * 1000 - MVV_LVA_VALUE[attacker]

def calculate_time_ns(base_time, increment):
    available_time = base_time * 0.045 + increment * 0.2
    roof_time = base_time * 0.1 - 20
    available_time = min(available_time, roof_time) * 1000000
    return available_time

class UltraBrick:
    def __init__(self):
        self.name = "UltraBrick"
        self.author = "Riccardo De Ponti"
        self.board = chess.Board()
        self.player = chess.WHITE
        self.nodes = 0
        self.start_time = 0
        self.stop_time = None
        self.middlegame_tables, self.endgame_tables = PeSTO.init_tables()

    def set_fen(self, fen_string):
        self.board.set_fen(fen_string)

    def position_eval(self):
        if self.board.is_stalemate():
            return engine.Cp(0)
        if self.board.is_checkmate():
            return engine.Mate(-1)

        middlegame = [0, 0]
        endgame = [0, 0]
        game_phase = 0
        game_phase_values = (0, 0, 1, 1, 1, 1, 2, 2, 4, 4, 0, 0)

        for piece_type in chess.PIECE_TYPES:
            for color in chess.COLORS:
                for square in self.board.pieces(piece_type, color):
                    piece_index = (2 * (piece_type - 1) + color)
                    middlegame[color] += self.middlegame_tables[piece_index][square]
                    endgame[color] += self.endgame_tables[piece_index][square]
                    game_phase += game_phase_values[piece_index]

        middlegame_score = middlegame[chess.WHITE] - middlegame[chess.BLACK]
        endgame_score = endgame[chess.WHITE] - endgame[chess.BLACK]
        middlegame_phase = game_phase
        middlegame_phase = min(middlegame_phase, 24)
        endgame_phase = 24 - middlegame_phase
        value = (middlegame_score * middlegame_phase + endgame_score * endgame_phase) / 24

        if self.board.turn == chess.BLACK:
            value = - value

        return engine.Cp(int(value))

    def print_info(self, depth, best_eval, best_move, seldepth=None):

        seldepth_part = f"seldepth {seldepth} " if seldepth else ""

        print(f"info depth {depth} {seldepth_part}nodes {self.nodes} "
              f"nps {int((self.nodes * 1000000000) / (time.perf_counter_ns() - self.start_time))} "
              f"score {format_eval(best_eval)} pv {best_move}",
              flush=True)

    """ I use time.perf_counter_ns() instead of time.time_ns() because in some environments time.time_ns() does not 
    update reliably, and the program crashes with "divide by zero" while calculating 
    ((self.nodes * 1000000000) / (time.perf_counter_ns() - self.start_time)). 
    """

    def negamax(self, depth, alpha, beta):

        if depth == 0:
            self.nodes += 1
            return self.position_eval()
        legal_moves = list(self.board.legal_moves)
        if not legal_moves:
            self.nodes += 1
            return self.position_eval()
        legal_moves.sort(key=lambda m: mvv_lva_eval(board=self.board, move=m), reverse=True)
        best_eval = NEGATIVE_INFINITY
        for eval_move in legal_moves:
            self.board.push(eval_move)
            temp_eval = -self.negamax(depth=depth-1, alpha=-beta, beta=-alpha)
            self.board.pop()

            if temp_eval == engine.Mate((depth+1)//2):  # we found the shortest mate
                self.nodes += 1
                return temp_eval

            best_eval = max(best_eval, temp_eval)
            alpha = max(alpha, best_eval)
            if alpha >= beta:
                break
        if best_eval.is_mate() and best_eval.mate() < 0:
            best_eval = engine.Mate(best_eval.mate() - 1)
        self.nodes += 1
        return best_eval

    def is_running(self):
        if self.stop_time is None or time.perf_counter_ns() < self.stop_time:
            return True
        else:
            return False

    def negamax_root(self, move_time, white_time, black_time, white_increment=0, black_increment=0):
        self.start_time = time.perf_counter_ns()
        self.nodes = 0
        best_eval = NEGATIVE_INFINITY
        depth = 1

        legal_moves = list(self.board.legal_moves)
        if not legal_moves:
            return "(none)"
        legal_moves.sort(key=lambda m: mvv_lva_eval(board=self.board, move=m), reverse=True)

        if self.board.turn is chess.WHITE:
            self.player = chess.WHITE
        else:
            self.player = chess.BLACK

        # According to UCI definitions engine is always maximising, no matter if white or black

        # Populate a list of list with legal moves and temporary evaluations
        moves_list = []
        for append_move in legal_moves:
            moves_list.append([append_move, engine.Cp(0)])

        # Set stop time for search
        # UCI uses milliseconds
        # We are using nanoseconds (1 ns = 1/1.000.000.000 s = 1/1.000.000 ms)
        if move_time != 0:
            self.stop_time = self.start_time + move_time * 950000
        elif self.board.turn == chess.WHITE:
            if white_time is None:
                self.stop_time = None
            else:
                self.stop_time = self.start_time + calculate_time_ns(white_time, white_increment)
        else:
            if black_time is None:
                self.stop_time = None
            else:
                self.stop_time = self.start_time + calculate_time_ns(black_time, black_increment)
        if len(moves_list) == 1:
            cap_time = self.start_time + 2000000000
            if self.stop_time is None:
                self.stop_time = cap_time
            else:
                self.stop_time = min(self.stop_time, cap_time)

        # Iterate search at increasing depth until time runs out.
        completed_loop = True
        best_eval = moves_list[0][1]
        while self.is_running():
            alpha = NEGATIVE_INFINITY
            beta = POSITIVE_INFINITY
            # A list of evaluated moves
            evaluated_moves_list = []
            for i in range(len(moves_list)):
                if not self.is_running():
                    break
                self.board.push(moves_list[i][0])
                print(f"info depth {depth} currmove {moves_list[i][0]} currmovenumber {i + 1}")
                evaluated_moves_list.append([moves_list[i][0], -self.negamax(depth=depth-1, alpha=-beta, beta=-alpha)])
                self.board.pop()

                if evaluated_moves_list[i][1] == engine.Mate((depth+1)//2): # we found the shortest mate
                    best_eval = evaluated_moves_list[i][1]
                    best_move = evaluated_moves_list[i][0]
                    self.nodes += 1
                    self.print_info(depth, best_eval, best_move)
                    print(f"info score {format_eval(best_eval)} depth {depth-1}", flush=True)
                    return best_move

                alpha = max(alpha, evaluated_moves_list[i][1])
                if alpha >= beta:
                    break
            completed_loop = len(moves_list) == len(evaluated_moves_list)
            if evaluated_moves_list:
                moves_list = copy.deepcopy(evaluated_moves_list)

            """ We sort the moves list
            """
            moves_list = sort_moves(moves_list)
            best_eval = moves_list[0][1]
            best_move = moves_list[0][0]

            if completed_loop:
                if best_eval == engine.Mate(-((depth + 1) // 2)):  # best move is shortest mate possible for opponent
                    self.nodes += 1
                    self.print_info(depth, best_eval, best_move)
                    print(f"info score {format_eval(best_eval)} depth {depth}", flush=True)
                    return best_move
                self.print_info(depth=depth, best_eval=best_eval, best_move=best_move)
            else:
                self.print_info(depth=depth-1, best_eval=best_eval, best_move=best_move, seldepth=depth)
            depth += 1

        self.nodes += 1
        if completed_loop:
            print(f"info score {format_eval(best_eval)} depth {depth - 1}", flush=True)
        else:
            print(f"info score {format_eval(best_eval)} depth {depth - 2} seldepth {depth-1}", flush=True)

        return moves_list[0][0]

def int_after_token(command, order, default):
    result = default
    if len(command) > order + 1:
        try:
            result = int(command[order + 1])
        except ValueError:
            pass
    return result


def main():

    ultrabrick = UltraBrick()

    while True:
        command_string = input()

        command = command_string.split()
        if len(command) == 0:
            continue

        if command[0] == "uci":
            print(f"id name {ultrabrick.name}")
            print(f"id author {ultrabrick.author}")
            print("uciok")

        elif command[0] == "isready":
            print("readyok")

        elif command[0] == "ucinewgame":
            ultrabrick.board.reset()

        elif command[0] == "quit":
            quit()

        elif command[0] == "position":
            if command[1] == "fen":
                if "moves" in command:
                    moves_index = command.index("moves")
                    ultrabrick.set_fen(' '.join(command[2:moves_index]))
                    for move in command[moves_index + 1:]:
                        ultrabrick.board.push_uci(move)
                else:
                    ultrabrick.set_fen(' '.join(command[2:]))
            elif command[1] == "startpos":
                ultrabrick.board.reset()
                if len(command) > 2:
                    if command[2] == "moves":
                        ultrabrick.board.reset()
                        for move in command[3:]:
                            ultrabrick.board.push_uci(move)

        elif command[0] == "go":
            movetime = 0
            wtime = None
            btime = None
            winc = 0
            binc = 0
            for order, token in enumerate(command):
                if token == "movetime":
                    movetime = int_after_token(order=order, command=command, default=0)
                if token == "wtime":
                    wtime = int_after_token(order=order, command=command, default=None)
                if token == "btime":
                    btime = int_after_token(order=order, command=command, default=None)
                if token == "winc":
                    winc = int_after_token(order=order, command=command, default=0)
                if token == "binc":
                    binc = int_after_token(order=order, command=command, default=0)
            print(f"bestmove {ultrabrick.negamax_root(move_time=movetime, white_time=wtime, black_time=btime, white_increment=winc, black_increment=binc)}")

if __name__ == "__main__":
    main()
