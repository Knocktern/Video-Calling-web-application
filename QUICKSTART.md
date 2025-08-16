# Quick Start Guide

Get your Discord-like video calling app running in 5 minutes!

## Prerequisites

- Python 3.7+ installed
- MySQL server running
- Modern web browser

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Run Setup (Recommended)

```bash
python setup.py
```

This will:
- Check your Python version
- Verify all dependencies are installed
- Configure your database connection
- Create the database and tables
- Update the app configuration

## Step 3: Manual Setup (Alternative)

If you prefer manual setup:

1. **Create MySQL database:**
   ```sql
   CREATE DATABASE video_calling_app;
   ```

2. **Import schema:**
   ```bash
   mysql -u root -p video_calling_app < schema.sql
   ```

3. **Update database config in `app.py`:**
   ```python
   DB_CONFIG = {
       'host': 'localhost',
       'user': 'root',  # Your MySQL username
       'password': '',  # Your MySQL password
       'database': 'video_calling_app'
   }
   ```

## Step 4: Run the Application

```bash
python app.py
```

## Step 5: Test the App

1. Open `http://localhost:5000` in your browser
2. Create a new account
3. Open the app in a second browser (different browser or incognito)
4. Create another account
5. Join the same room from both browsers
6. Start video calling!

## Troubleshooting

### Database Connection Issues
- Ensure MySQL is running
- Check username/password in `app.py`
- Verify database exists

### Video Not Working
- Allow camera/microphone permissions
- Use HTTPS or localhost (required for media access)
- Try Chrome or Firefox

### Dependencies Issues
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

## Features to Test

- ✅ User registration and login
- ✅ Create and join rooms
- ✅ Video calling between users
- ✅ Screen sharing
- ✅ Mute/unmute microphone
- ✅ Real-time member list
- ✅ End call functionality

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check the [troubleshooting section](README.md#troubleshooting) for common issues
- Customize the app for your needs

Happy video calling! 🎥📞
