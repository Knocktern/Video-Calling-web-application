# Discord-like Video Calling App

A minimal but functional Discord-like web application with video calling capabilities, built with Flask, WebRTC, Socket.IO, and MySQL.

## Features

### 🔐 User Authentication
- Secure user registration and login
- Password hashing using Werkzeug (pbkdf2:sha256)
- Session management with Flask-Login
- Duplicate username prevention

### 🏠 Discord-like Rooms
- Create and join rooms
- Room member management
- Real-time member status updates
- Room-based access control

### 📹 Video Calling & Screen Sharing
- Peer-to-peer video/audio calling using WebRTC
- Screen sharing functionality
- Mute/unmute microphone
- End call functionality
- Real-time signaling via Socket.IO

### 🎨 Modern UI
- Clean, responsive design
- Dark theme for video calling interface
- Mobile-friendly layout
- Real-time member list

## Prerequisites

- Python 3.7+
- MySQL 5.7+ or MySQL 8.0+
- Modern web browser (Chrome, Firefox, Safari, Edge)

## Installation

### 1. Clone or Download the Project
```bash
# If using git
git clone <repository-url>
cd video-calling-app

# Or simply download and extract the files
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Set Up MySQL Database

#### Option A: Using MySQL Command Line
```bash
mysql -u root -p
```

Then run the SQL commands from `schema.sql`:
```sql
-- Create database (run this first)
CREATE DATABASE IF NOT EXISTS video_calling_app;
USE video_calling_app;

-- Users table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Rooms table
CREATE TABLE rooms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Room members table (many-to-many relationship)
CREATE TABLE room_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    room_id INT NOT NULL,
    user_id INT NOT NULL,
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_room_user (room_id, user_id)
);

-- Insert some sample data for testing
INSERT INTO rooms (name) VALUES 
('General'),
('Gaming'),
('Work'),
('Study Group');
```

#### Option B: Using MySQL Workbench or phpMyAdmin
1. Create a new database named `video_calling_app`
2. Import the `schema.sql` file

### 4. Configure Database Connection

Edit `app.py` and update the database configuration:

```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',  # Change to your MySQL username
    'password': '',  # Change to your MySQL password
    'database': 'video_calling_app'
}
```

### 5. Run the Application
```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Usage

### 1. Create Accounts
1. Open `http://localhost:5000` in your browser
2. Click "Sign Up" to create a new account
3. Enter a username and password
4. You'll be automatically logged in after registration

### 2. Test Video Calling
1. Open the application in two different browsers (e.g., Chrome and Firefox)
2. Create accounts with different usernames
3. Log in with both accounts
4. Create a room or join an existing one
5. Click "Enter Room" to start video calling
6. Allow camera and microphone permissions when prompted

### 3. Video Calling Features
- **Mute/Unmute**: Click the mute button to toggle microphone
- **Screen Sharing**: Click "Share Screen" to share your screen
- **End Call**: Click "End Call" to leave the room
- **Member List**: View all active members in the sidebar

## Project Structure

```
video-calling-app/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── schema.sql            # MySQL database schema
├── README.md             # This file
├── templates/            # HTML templates
│   ├── signup.html       # User registration page
│   ├── login.html        # User login page
│   ├── rooms.html        # Rooms list page
│   └── room.html         # Video calling interface
└── static/               # Static files
    └── script.js         # WebRTC and Socket.IO client logic
```

## Technical Details

### Backend Technologies
- **Flask**: Web framework
- **Flask-SocketIO**: Real-time communication
- **Flask-Login**: Session management
- **MySQL**: Database
- **Werkzeug**: Password hashing

### Frontend Technologies
- **WebRTC**: Peer-to-peer video/audio communication
- **Socket.IO**: Real-time signaling
- **HTML5/CSS3**: Modern UI
- **Vanilla JavaScript**: Client-side logic

### WebRTC Configuration
- **STUN Server**: `stun:stun.l.google.com:19302`
- **Video Codec**: Browser default (usually H.264)
- **Audio Codec**: Browser default (usually Opus)

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Verify MySQL is running
   - Check database credentials in `app.py`
   - Ensure database `video_calling_app` exists

2. **Camera/Microphone Not Working**
   - Check browser permissions
   - Ensure HTTPS or localhost (required for media access)
   - Try refreshing the page

3. **Video Call Not Connecting**
   - Check firewall settings
   - Ensure both users are in the same room
   - Check browser console for errors

4. **Screen Sharing Not Working**
   - Ensure browser supports `getDisplayMedia()`
   - Check browser permissions
   - Try Chrome or Firefox (best compatibility)

### Browser Compatibility
- **Chrome**: Full support
- **Firefox**: Full support
- **Safari**: Limited support (may need HTTPS)
- **Edge**: Full support

## Security Notes

- Change the `SECRET_KEY` in production
- Use HTTPS in production
- Implement proper user input validation
- Consider rate limiting for production use
- Use environment variables for sensitive data

## Development

### Adding New Features
1. Modify `app.py` for backend logic
2. Update templates for UI changes
3. Modify `static/script.js` for client-side functionality
4. Test with multiple browsers

### Database Schema Changes
1. Update `schema.sql`
2. Modify relevant Flask routes
3. Test user registration and room creation

## License

This project is for educational purposes. Feel free to modify and use as needed.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review browser console for errors
3. Ensure all dependencies are installed
4. Verify database setup is correct
