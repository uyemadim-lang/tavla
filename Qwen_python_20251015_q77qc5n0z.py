import random
import math
import time
from copy import deepcopy

# ======================
# 1. BOARD SINIFI
# ======================

class Board:
    def __init__(self):
        # 24 pozisyon: indeks 0 = pozisyon 1, indeks 23 = pozisyon 24
        self.points = [{'white': 0, 'black': 0} for _ in range(24)]
        
        # Başlangıç pozisyonu (Backgammon standart)
        self.points[0]['black'] = 2      # pozisyon 1
        self.points[5]['black'] = 5      # pozisyon 6
        self.points[7]['black'] = 3      # pozisyon 8
        self.points[11]['black'] = 5     # pozisyon 12

        self.points[23]['white'] = 2     # pozisyon 24
        self.points[18]['white'] = 5     # pozisyon 19
        self.points[16]['white'] = 3     # pozisyon 17
        self.points[12]['white'] = 5     # pozisyon 13

        self.bar = {'white': 0, 'black': 0}
        self.off = {'white': 0, 'black': 0}
        self.turn = 'white'
        self.cube_value = 1
        self.cube_owner = None
        self.game_score = {'white': 0, 'black': 0}

    def copy(self):
        """Derin kopya oluştur (AI simülasyonları için kritik)"""
        new_board = Board()
        new_board.points = [{'white': p['white'], 'black': p['black']} for p in self.points]
        new_board.bar = {'white': self.bar['white'], 'black': self.bar['black']}
        new_board.off = {'white': self.off['white'], 'black': self.off['black']}
        new_board.turn = self.turn
        new_board.cube_value = self.cube_value
        new_board.cube_owner = self.cube_owner
        new_board.game_score = self.game_score.copy()
        return new_board

# ======================
# 2. YARDIMCI FONKSİYONLAR
# ======================

def is_point_open(board, point_index, player):
    """Rakip tek puldan fazlaysa kapalı, girilemez."""
    opponent = 'black' if player == 'white' else 'white'
    return board.points[point_index][opponent] <= 1

def get_home_board_range(player):
    """Beyaz için 0-5 (pozisyon 1-6), siyah için 18-23 (pozisyon 19-24)"""
    return (0, 6) if player == 'white' else (18, 24)

def all_checkers_in_home(board, player):
    """Çıkış yapabilmek için tüm pullar evde mi?"""
    start, end = get_home_board_range(player)
    total_on_board = sum(board.points[i][player] for i in range(24))
    total_in_home = sum(board.points[i][player] for i in range(start, end))
    return total_on_board == total_in_home and board.bar[player] == 0

def roll_dice():
    d1, d2 = random.randint(1, 6), random.randint(1, 6)
    if d1 == d2:
        return [d1, d1, d1, d1]
    else:
        return [d1, d2]

def is_game_over(board):
    return board.off['white'] == 15 or board.off['black'] == 15

def get_winner(board):
    if board.off['white'] == 15:
        return 'white'
    elif board.off['black'] == 15:
        return 'black'
    return None

# ======================
# 3. HAMLE ÜRETİMİ
# ======================

from itertools import permutations

def get_all_valid_moves(board, dice, player):
    if not dice:
        return [[]]
    if board.bar[player] > 0:
        return _get_moves_from_bar(board, dice, player)
    else:
        return _get_moves_from_board(board, dice, player)

def _get_moves_from_bar(board, dice, player):
    results = []
    _dfs_from_bar(board, list(dice), player, [], results)
    return results

def _dfs_from_bar(board, remaining_dice, player, current_moves, results):
    if not remaining_dice:
        results.append(current_moves[:])
        return
    used = set()
    for i, die in enumerate(remaining_dice):
        if die in used:
            continue
        used.add(die)
        if player == 'white':
            target = die - 1
        else:
            target = 24 - die
        if 0 <= target < 24 and is_point_open(board, target, player):
            current_moves.append(('bar', target))
            new_dice = remaining_dice[:i] + remaining_dice[i+1:]
            _dfs_from_bar(board, new_dice, player, current_moves, results)
            current_moves.pop()

def _get_moves_from_board(board, dice, player):
    all_sequences = set()
    can_bear_off = all_checkers_in_home(board, player)
    for dice_order in set(permutations(dice)):
        _dfs_from_board(board, list(dice_order), player, [], all_sequences, can_bear_off)
    return [list(seq) for seq in all_sequences]

def _dfs_from_board(board, remaining_dice, player, current_moves, all_sequences, can_bear_off):
    if not remaining_dice:
        all_sequences.add(tuple(current_moves))
        return
    die = remaining_dice[0]
    rest_dice = remaining_dice[1:]
    found_any = False
    for from_idx in range(24):
        if board.points[from_idx][player] == 0:
            continue
        if player == 'white':
            to_idx = from_idx + die
        else:
            to_idx = from_idx - die
        # Çıkış
        if can_bear_off:
            if player == 'white' and from_idx < 6:
                if to_idx >= 6:
                    current_moves.append((from_idx, 'off'))
                    _dfs_from_board(board, rest_dice, player, current_moves, all_sequences, can_bear_off)
                    current_moves.pop()
                    found_any = True
                    continue
            elif player == 'black' and from_idx >= 18:
                if to_idx < 18:
                    current_moves.append((from_idx, 'off'))
                    _dfs_from_board(board, rest_dice, player, current_moves, all_sequences, can_bear_off)
                    current_moves.pop()
                    found_any = True
                    continue
        # Normal hareket
        if 0 <= to_idx < 24 and is_point_open(board, to_idx, player):
            current_moves.append((from_idx, to_idx))
            _dfs_from_board(board, rest_dice, player, current_moves, all_sequences, can_bear_off)
            current_moves.pop()
            found_any = True

# ======================
# 4. HAMLE UYGULAMA
# ======================

def apply_move_sequence(board, move_seq, player):
    opponent = 'black' if player == 'white' else 'white'
    for from_pos, to_pos in move_seq:
        if from_pos == 'bar':
            board.bar[player] -= 1
        else:
            board.points[from_pos][player] -= 1
        if to_pos == 'off':
            board.off[player] += 1
        else:
            if board.points[to_pos][opponent] == 1:
                board.points[to_pos][opponent] = 0
                board.bar[opponent] += 1
            board.points[to_pos][player] += 1

# ======================
# 5. SKORLAMA (MARS / BACKGAMMON)
# ======================

def get_win_multiplier(board, winner):
    loser = 'black' if winner == 'white' else 'white'
    if board.off[loser] == 0:
        loser_checkers_on_board = [i for i in range(24) if board.points[i][loser] > 0]
        if not loser_checkers_on_board:
            return 1
        loser_home_start, loser_home_end = get_home_board_range(loser)
        all_in_home = all(loser_home_start <= pos < loser_home_end for pos in loser_checkers_on_board)
        if all_in_home:
            return 2  # Mars
        else:
            return 3  # Backgammon
    return 1

# ======================
# 6. DUBLE KÜP
# ======================

def can_double(board, player):
    if board.cube_owner is None:
        return True
    return board.cube_owner == player

def offer_double(board, player):
    board.cube_value *= 2
    board.cube_owner = 'black' if player == 'white' else 'white'

def reject_double(board, player_who_rejected):
    winner = 'black' if player_who_rejected == 'white' else 'white'
    board.game_score[winner] += board.cube_value
    board.off['white'] = 15 if winner == 'white' else 0
    board.off['black'] = 15 if winner == 'black' else 0

# ======================
# 7. RULE-BASED AI (KOLAY)
# ======================

def get_ai_move(board, dice, player):
    all_moves = get_all_valid_moves(board, dice, player)
    if not all_moves:
        return []
    if len(all_moves) == 1:
        return all_moves[0]
    scored_moves = []
    for move_seq in all_moves:
        score = _score_move_sequence(board, move_seq, player)
        scored_moves.append((score, move_seq))
    max_score = max(score for score, _ in scored_moves)
    best_moves = [move for score, move in scored_moves if score == max_score]
    return random.choice(best_moves)

def _score_move_sequence(board, move_seq, player):
    score = 0
    opponent = 'black' if player == 'white' else 'white'
    for from_pos, to_pos in move_seq:
        if to_pos != 'off' and to_pos is not None:
            if board.points[to_pos][opponent] == 1:
                score += 10  # Vurma
            current_own = board.points[to_pos][player]
            if current_own == 1:
                score += 3   # Blokaj oluşturma
            elif current_own >= 2:
                score += 1
            home_start, home_end = get_home_board_range(player)
            if home_start <= to_pos < home_end:
                score += 2   # Eve taşıma
    return score

# ======================
# 8. MCTS AI (ORTA/ZOR)
# ======================

def evaluate_board(board, player):
    winner = get_winner(board)
    if winner == player:
        return 1.0
    elif winner is not None:
        return -1.0
    score = 0
    opponent = 'black' if player == 'white' else 'white'
    score += board.off[player] * 0.1
    score -= board.off[opponent] * 0.1
    score -= board.bar[player] * 0.2
    score += board.bar[opponent] * 0.2
    home_start, home_end = get_home_board_range(player)
    home_count = sum(board.points[i][player] for i in range(home_start, home_end))
    score += home_count * 0.02
    for i in range(24):
        if board.points[i][player] >= 2:
            score += 0.03
    return max(-1.0, min(1.0, score))

class MCTSNode:
    def __init__(self, board, dice, player, parent=None, move=None):
        self.board = board
        self.dice = dice
        self.player = player
        self.parent = parent
        self.move = move
        self.children = []
        self.visits = 0
        self.total_reward = 0.0
        self.untried_moves = None

    def is_fully_expanded(self):
        if self.untried_moves is None:
            self.untried_moves = get_all_valid_moves(self.board, self.dice, self.player)
        return len(self.children) == len(self.untried_moves)

    def best_child(self, c_param=1.4):
        choices_weights = [
            (child.total_reward / child.visits) +
            c_param * math.sqrt((2 * math.log(self.visits) / child.visits))
            for child in self.children
        ]
        return self.children[choices_weights.index(max(choices_weights))]

    def expand(self):
        if self.untried_moves is None:
            self.untried_moves = get_all_valid_moves(self.board, self.dice, self.player)
        if not self.untried_moves:
            return self
        move = self.untried_moves.pop()
        new_board = self.board.copy()
        apply_move_sequence(new_board, move, self.player)
        next_player = 'black' if self.player == 'white' else 'white'
        child_node = MCTSNode(
            board=new_board,
            dice=[],
            player=next_player,
            parent=self,
            move=move
        )
        self.children.append(child_node)
        return child_node

    def rollout(self):
        current_board = self.board.copy()
        current_player = self.player
        while not is_game_over(current_board):
            dice = roll_dice()
            moves = get_all_valid_moves(current_board, dice, current_player)
            if moves:
                move = get_ai_move(current_board, dice, current_player)
                if not move:
                    move = random.choice(moves)
                apply_move_sequence(current_board, move, current_player)
            current_player = 'black' if current_player == 'white' else 'white'
        return evaluate_board(current_board, self.player)

    def backpropagate(self, reward):
        self.visits += 1
        self.total_reward += reward
        if self.parent:
            self.parent.backpropagate(reward)

def get_mcts_move_timed(board, dice, player, max_time_seconds=2.5):
    root = MCTSNode(board=board.copy(), dice=dice, player=player)
    start_time = time.time()
    iterations = 0
    while time.time() - start_time < max_time_seconds:
        node = root
        while node.is_fully_expanded() and node.children:
            node = node.best_child()
        if not is_game_over(node.board):
            node = node.expand()
        reward = node.rollout()
        node.backpropagate(reward)
        iterations += 1
    if not root.children:
        return []
    best_child = max(root.children, key=lambda c: c.visits)
    return best_child.move

# ======================
# 9. DUBLE KARARI (AI İÇİN)
# ======================

def should_ai_double(board, player, simulations=200):
    wins = 0
    for _ in range(simulations):
        sim_board = board.copy()
        current_player = player
        while not is_game_over(sim_board):
            dice = roll_dice()
            moves = get_all_valid_moves(sim_board, dice, current_player)
            if moves:
                move = get_ai_move(sim_board, dice, current_player)
                apply_move_sequence(sim_board, move, current_player)
            current_player = 'black' if current_player == 'white' else 'white'
        if get_winner(sim_board) == player:
            wins += 1
    win_prob = wins / simulations
    return win_prob >= 0.70