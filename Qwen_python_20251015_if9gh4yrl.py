from flask import Flask, jsonify, request, session, send_from_directory
from game_engine import (
    Board, get_all_valid_moves, get_ai_move, get_mcts_move_timed,
    apply_move_sequence, is_game_over, get_winner, can_double, offer_double,
    reject_double, get_win_multiplier, roll_dice, should_ai_double
)
import random
import os

app = Flask(__name__, static_folder='../frontend')
app.secret_key = os.environ.get('SECRET_KEY', 'backgammon-ai-secret-key-2025')

# ======================
# YARDIMCI FONKSİYONLAR
# ======================

def load_board():
    data = session.get('board')
    if not data:
        return None
    board = Board()
    board.points = data['points']
    board.bar = data['bar']
    board.off = data['off']
    board.turn = data['turn']
    board.cube_value = data['cube_value']
    board.cube_owner = data['cube_owner']
    board.game_score = data['game_score']
    return board

def save_board(board):
    session['board'] = {
        'points': board.points,
        'bar': board.bar,
        'off': board.off,
        'turn': board.turn,
        'cube_value': board.cube_value,
        'cube_owner': board.cube_owner,
        'game_score': board.game_score
    }

def serialize_board(board):
    return {
        'points': board.points,
        'bar': board.bar,
        'off': board.off,
        'turn': board.turn,
        'cube_value': board.cube_value,
        'cube_owner': board.cube_owner,
        'game_score': board.game_score,
        'is_game_over': is_game_over(board),
        'winner': get_winner(board)
    }

# ======================
# ROUTE'LAR
# ======================

@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def static_proxy(path):
    return send_from_directory(app.static_folder, path)

@app.route('/api/new_game', methods=['POST'])
def new_game():
    session.clear()
    board = Board()
    save_board(board)
    session['ai_level'] = 'mcts_fast'
    return jsonify(serialize_board(board))

@app.route('/api/roll_dice', methods=['POST'])
def roll_dice_endpoint():
    board = load_board()
    if not board or is_game_over(board):
        return jsonify({'error': 'Oyun bitti veya başlamadı'}), 400
    dice = roll_dice()
    session['current_dice'] = dice
    return jsonify({'dice': dice})

@app.route('/api/move', methods=['POST'])
def make_move():
    data = request.json
    move_seq = data.get('moves')
    dice = data.get('dice')
    if not move_seq or not dice:
        return jsonify({'error': 'Hamle veya zar eksik'}), 400

    board = load_board()
    if not board or is_game_over(board):
        return jsonify({'error': 'Oyun bitti'}), 400

    player = board.turn
    all_valid = get_all_valid_moves(board, dice, player)
    if move_seq not in all_valid:
        return jsonify({'error': 'Geçersiz hamle'}), 400

    apply_move_sequence(board, move_seq, player)
    board.turn = 'black' if player == 'white' else 'white'

    winner = get_winner(board)
    if winner:
        multiplier = get_win_multiplier(board, winner)
        points = board.cube_value * multiplier
        board.game_score[winner] += points
        save_board(board)
        return jsonify({
            'status': 'game_over',
            'winner': winner,
            'points': points,
            'multiplier': multiplier,
            'board': serialize_board(board)
        })

    save_board(board)
    return jsonify({'status': 'success', 'board': serialize_board(board)})

@app.route('/api/ai_move', methods=['POST'])
def ai_move():
    board = load_board()
    if not board or board.turn != 'black' or is_game_over(board):
        return jsonify({'error': 'AI hamlesi yapılamaz'}), 400

    dice = roll_dice()
    ai_level = session.get('ai_level', 'mcts_fast')
    if ai_level == 'rule':
        move = get_ai_move(board, dice, 'black')
    else:
        move = get_mcts_move_timed(board, dice, 'black', max_time_seconds=2.0)

    if move:
        apply_move_sequence(board, move, 'black')
        board.turn = 'white'
        winner = get_winner(board)
        if winner:
            multiplier = get_win_multiplier(board, winner)
            points = board.cube_value * multiplier
            board.game_score[winner] += points
            save_board(board)
            return jsonify({
                'status': 'game_over',
                'winner': winner,
                'points': points,
                'multiplier': multiplier,
                'board': serialize_board(board),
                'ai_move': move,
                'dice': dice
            })

    save_board(board)
    return jsonify({
        'status': 'success',
        'board': serialize_board(board),
        'ai_move': move,
        'dice': dice
    })

@app.route('/api/double', methods=['POST'])
def double_cube():
    board = load_board()
    if not board or board.turn != 'white' or is_game_over(board):
        return jsonify({'error': 'Duble yapılamaz'}), 400

    if not can_double(board, 'white'):
        return jsonify({'error': 'Duble hakkı yok'}), 400

    # AI kararı: %70 kabul
    ai_accepts = random.random() > 0.3
    if ai_accepts:
        offer_double(board, 'white')
        board.turn = 'white'  # Dubleden sonra yine beyaz hamle yapar
        save_board(board)
        return jsonify({
            'status': 'double_accepted',
            'cube_value': board.cube_value,
            'cube_owner': board.cube_owner,
            'board': serialize_board(board)
        })
    else:
        reject_double(board, 'black')
        save_board(board)
        return jsonify({
            'status': 'game_over',
            'winner': 'white',
            'points': board.cube_value,
            'board': serialize_board(board)
        })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)