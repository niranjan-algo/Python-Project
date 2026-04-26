import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'career-sphere-super-secret-key-123'
    # Use SQLite for local development
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///careersphere.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Ensure uploads folder exists in working directory
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'uploads')
    
    # Static folder for public profile images
    UPLOAD_FOLDER_STATIC = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'static', 'uploads')
    
    # Restrict file uploads to 16MB max
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
