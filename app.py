from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from datetime import datetime
import os
from collections import defaultdict

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this-in-production'
socketio = SocketIO(app, cors_allowed_origins="*")

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',  # Change to your MySQL username
    'password': 'sakibonlockdown',  # Change to your MySQL password
    'database': 'videocalltest' # Change to your MySQL database name
}

# Track room participants by SID
ROOM_PARTICIPANTS = defaultdict(dict)  # room_id -> { sid: username }
SID_TO_ROOM = {}  # sid -> room_id
SID_TO_USERNAME = {}  # sid -> username

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

class User(UserMixin):
    def __init__(self, id, username):
        self.id = id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, username FROM users WHERE id = %s", (user_id,))
        user_data = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user_data:
            return User(user_data['id'], user_data['username'])
        return None
    except Exception as e:
        print(f"Error loading user: {e}")
        return None

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('rooms'))
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if not username or not password:
            flash('Username and password are required')
            return render_template('signup.html')
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            
            # Check if username already exists
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            if cursor.fetchone():
                flash('Username already exists')
                return render_template('signup.html')
            
            # Create new user
            password_hash = generate_password_hash(password, method='pbkdf2:sha256')
            cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", 
                         (username, password_hash))
            conn.commit()
            
            # Get the new user's ID
            user_id = cursor.lastrowid
            cursor.close()
            conn.close()
            
            # Log in the new user
            user = User(user_id, username)
            login_user(user)
            flash('Account created successfully!')
            return redirect(url_for('rooms'))
            
        except Exception as e:
            flash(f'Error creating account: {e}')
            return render_template('signup.html')
    
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id, username, password_hash FROM users WHERE username = %s", (username,))
            user_data = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if user_data and check_password_hash(user_data['password_hash'], password):
                user = User(user_data['id'], user_data['username'])
                login_user(user)
                flash('Logged in successfully!')
                return redirect(url_for('rooms'))
            else:
                flash('Invalid username or password')
                
        except Exception as e:
            flash(f'Error during login: {e}')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully!')
    return redirect(url_for('login'))

@app.route('/rooms')
@login_required
def rooms():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get all rooms with member count
        cursor.execute("""
            SELECT r.*, COUNT(rm.user_id) as member_count 
            FROM rooms r 
            LEFT JOIN room_members rm ON r.id = rm.room_id 
            GROUP BY r.id 
            ORDER BY r.created_at DESC
        """)
        rooms = cursor.fetchall()
        
        # Get rooms where current user is a member
        cursor.execute("""
            SELECT room_id FROM room_members WHERE user_id = %s
        """, (current_user.id,))
        user_rooms = [row['room_id'] for row in cursor.fetchall()]
        
        cursor.close()
        conn.close()
        
        return render_template('rooms.html', rooms=rooms, user_rooms=user_rooms)
        
    except Exception as e:
        flash(f'Error loading rooms: {e}')
        return render_template('rooms.html', rooms=[], user_rooms=[])

@app.route('/create_room', methods=['POST'])
@login_required
def create_room():
    room_name = request.form['room_name']
    
    if not room_name:
        flash('Room name is required')
        return redirect(url_for('rooms'))
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("INSERT INTO rooms (name) VALUES (%s)", (room_name,))
        room_id = cursor.lastrowid
        
        # Add creator as member
        cursor.execute("INSERT INTO room_members (room_id, user_id) VALUES (%s, %s)", 
                      (room_id, current_user.id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        flash('Room created successfully!')
        return redirect(url_for('rooms'))
        
    except Exception as e:
        flash(f'Error creating room: {e}')
        return redirect(url_for('rooms'))

@app.route('/join_room/<int:room_id>')
@login_required
def join_room(room_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if user is already a member
        cursor.execute("SELECT id FROM room_members WHERE room_id = %s AND user_id = %s", 
                      (room_id, current_user.id))
        
        if not cursor.fetchone():
            cursor.execute("INSERT INTO room_members (room_id, user_id) VALUES (%s, %s)", 
                          (room_id, current_user.id))
            conn.commit()
            flash('Joined room successfully!')
        else:
            flash('You are already a member of this room')
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        flash(f'Error joining room: {e}')
    
    return redirect(url_for('rooms'))

@app.route('/room/<int:room_id>')
@login_required
def room(room_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check if user is a member of this room
        cursor.execute("""
            SELECT r.* FROM rooms r 
            JOIN room_members rm ON r.id = rm.room_id 
            WHERE r.id = %s AND rm.user_id = %s
        """, (room_id, current_user.id))
        
        room_data = cursor.fetchone()
        if not room_data:
            flash('You are not a member of this room')
            return redirect(url_for('rooms'))
        
        # Get room members
        cursor.execute("""
            SELECT u.username FROM users u 
            JOIN room_members rm ON u.id = rm.user_id 
            WHERE rm.room_id = %s
        """, (room_id,))
        
        members = [row['username'] for row in cursor.fetchall()]
        cursor.close()
        conn.close()
        
        return render_template('room.html', room=room_data, members=members)
        
    except Exception as e:
        flash(f'Error loading room: {e}')
        return redirect(url_for('rooms'))

@app.route('/leave_room/<int:room_id>')
@login_required
def leave_room(room_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM room_members WHERE room_id = %s AND user_id = %s", 
                      (room_id, current_user.id))
        conn.commit()
        cursor.close()
        conn.close()
        
        flash('Left room successfully!')
        
    except Exception as e:
        flash(f'Error leaving room: {e}')
    
    return redirect(url_for('rooms'))

# Socket.IO events for WebRTC signaling
@socketio.on('join')
def on_join(data):
    room_id = str(data['room'])
    join_room(room_id)
    # Track participant
    ROOM_PARTICIPANTS[room_id][request.sid] = current_user.username
    SID_TO_ROOM[request.sid] = room_id
    SID_TO_USERNAME[request.sid] = current_user.username
    # Send existing participants to the joiner (excluding self)
    others = [
        {'sid': sid, 'username': uname}
        for sid, uname in ROOM_PARTICIPANTS[room_id].items()
        if sid != request.sid
    ]
    emit('participants', {'participants': others}, to=request.sid)
    # Notify others in room
    emit('user_joined', {'sid': request.sid, 'username': current_user.username}, room=room_id, include_self=False)

@socketio.on('leave')
def on_leave(data):
    room_id = str(data['room'])
    leave_room(room_id)
    # Cleanup tracking
    ROOM_PARTICIPANTS[room_id].pop(request.sid, None)
    SID_TO_ROOM.pop(request.sid, None)
    username = SID_TO_USERNAME.pop(request.sid, None)
    emit('user_left', {'sid': request.sid, 'username': username}, room=room_id)

@socketio.on('disconnect')
def on_disconnect():
    sid = request.sid
    room_id = SID_TO_ROOM.pop(sid, None)
    username = SID_TO_USERNAME.pop(sid, None)
    if room_id:
        ROOM_PARTICIPANTS[room_id].pop(sid, None)
        emit('user_left', {'sid': sid, 'username': username}, room=room_id)

@socketio.on('offer')
def on_offer(data):
    to_sid = data.get('to')
    if not to_sid:
        return
    emit('offer', {
        'offer': data['offer'],
        'from': request.sid
    }, to=to_sid)

@socketio.on('answer')
def on_answer(data):
    to_sid = data.get('to')
    if not to_sid:
        return
    emit('answer', {
        'answer': data['answer'],
        'from': request.sid
    }, to=to_sid)

@socketio.on('ice_candidate')
def on_ice_candidate(data):
    to_sid = data.get('to')
    if not to_sid:
        return
    emit('ice_candidate', {
        'candidate': data['candidate'],
        'from': request.sid
    }, to=to_sid)

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
