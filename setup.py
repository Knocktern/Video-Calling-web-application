#!/usr/bin/env python3
"""
Setup script for Video Calling App
This script helps configure the database connection and run initial checks.
"""

import os
import sys
import mysql.connector
from mysql.connector import Error

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 7):
        print("❌ Python 3.7 or higher is required.")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def check_dependencies():
    """Check if required packages are installed."""
    required_packages = [
        'flask', 'flask-socketio', 'flask-login', 
        'mysql-connector-python', 'eventlet', 'werkzeug'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - not installed")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n📦 Install missing packages:")
        print(f"pip install {' '.join(missing_packages)}")
        return False
    return True

def test_database_connection(host, port, user, password, database):
    """Test database connection."""
    try:
        connection = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()
            print(f"✅ Database connected successfully")
            print(f"   MySQL version: {version[0]}")
            cursor.close()
            connection.close()
            return True
    except Error as e:
        print(f"❌ Database connection failed: {e}")
        return False

def create_database_schema(host, port, user, password, database):
    """Create database and tables."""
    try:
        # Connect without specifying database
        connection = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Create database
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database}")
            print(f"✅ Database '{database}' created/verified")
            
            # Use the database
            cursor.execute(f"USE {database}")
            
            # Create tables
            tables_sql = [
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS rooms (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS room_members (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    room_id INT NOT NULL,
                    user_id INT NOT NULL,
                    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    UNIQUE KEY unique_room_user (room_id, user_id)
                )
                """
            ]
            
            for sql in tables_sql:
                cursor.execute(sql)
            
            # Insert sample rooms
            sample_rooms = ['General', 'Gaming', 'Work', 'Study Group']
            for room_name in sample_rooms:
                cursor.execute(
                    "INSERT IGNORE INTO rooms (name) VALUES (%s)",
                    (room_name,)
                )
            
            connection.commit()
            print("✅ Database schema created successfully")
            print("✅ Sample rooms added")
            
            cursor.close()
            connection.close()
            return True
            
    except Error as e:
        print(f"❌ Error creating database schema: {e}")
        return False

def update_app_config(host, port, user, password, database):
    """Update the database configuration in app.py."""
    try:
        with open('app.py', 'r') as file:
            content = file.read()
        
        # Replace database configuration
        new_config = f"""DB_CONFIG = {{
    'host': '{host}',
    'port': {port},
    'user': '{user}',
    'password': '{password}',
    'database': '{database}'
}}"""
        
        # Find and replace the DB_CONFIG section
        import re
        pattern = r'DB_CONFIG\s*=\s*\{[^}]*\}'
        updated_content = re.sub(pattern, new_config, content, flags=re.DOTALL)
        
        with open('app.py', 'w') as file:
            file.write(updated_content)
        
        print("✅ Database configuration updated in app.py")
        return True
        
    except Exception as e:
        print(f"❌ Error updating app.py: {e}")
        return False

def main():
    print("🚀 Video Calling App Setup")
    print("=" * 40)
    
    # Check Python version
    if not check_python_version():
        return
    
    print("\n📦 Checking dependencies...")
    if not check_dependencies():
        print("\nPlease install missing dependencies and run setup again.")
        return
    
    print("\n🗄️  Database Configuration")
    print("-" * 30)
    
    # Get database configuration
    host = input("MySQL Host (default: localhost): ").strip() or "localhost"
    port_input = input("MySQL Port (default: 3306): ").strip() or "3306"
    port = int(port_input)
    user = input("MySQL Username (default: root): ").strip() or "root"
    password = input("MySQL Password (leave empty if none): ").strip()
    database = input("Database Name (default: video_calling_app): ").strip() or "video_calling_app"
    
    print(f"\n🔗 Testing database connection...")
    if not test_database_connection(host, port, user, password, database):
        print("\n❌ Cannot connect to database. Please check your MySQL settings.")
        return
    
    print(f"\n🏗️  Creating database schema...")
    if not create_database_schema(host, port, user, password, database):
        print("\n❌ Failed to create database schema.")
        return
    
    print(f"\n⚙️  Updating application configuration...")
    if not update_app_config(host, port, user, password, database):
        print("\n❌ Failed to update application configuration.")
        return
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Run the application: python app.py")
    print("2. Open http://localhost:5000 in your browser")
    print("3. Create accounts and test video calling")
    print("\n💡 Tip: Test with two different browsers for video calling")

if __name__ == "__main__":
    main()
