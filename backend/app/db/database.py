"""
Firebase Firestore Database Configuration
Replaces SQLAlchemy/PostgreSQL with Firestore
"""
import os
import json
import base64
from pathlib import Path
from typing import Optional
import firebase_admin
from firebase_admin import credentials, firestore
from app.core.config import settings


# Global Firestore client
db: Optional[firestore.Client] = None


def init_firebase():
    """Initialize Firebase Admin SDK and Firestore client"""
    global db
    
    if db is not None:
        return db
    
    try:
        # Check if Firebase is already initialized
        if firebase_admin._apps:
            db = firestore.client()
            print("✓ Using existing Firebase app")
            return db
        
        # Initialize Firebase credentials
        cred = None
        
        # Option 1: Use credentials from JSON file
        if settings.FIREBASE_CREDENTIALS_PATH:
            cred_path = Path(settings.FIREBASE_CREDENTIALS_PATH)
            if cred_path.exists():
                cred = credentials.Certificate(str(cred_path))
                print(f"✓ Loaded Firebase credentials from: {cred_path}")
            else:
                # Try relative to backend directory
                backend_dir = Path(__file__).parent.parent.parent
                cred_path = backend_dir / settings.FIREBASE_CREDENTIALS_PATH
                if cred_path.exists():
                    cred = credentials.Certificate(str(cred_path))
                    print(f"✓ Loaded Firebase credentials from: {cred_path}")
        
        # Option 2: Use base64 encoded JSON from environment variable
        if not cred and settings.FIREBASE_CREDENTIALS_JSON:
            try:
                cred_json = base64.b64decode(settings.FIREBASE_CREDENTIALS_JSON).decode('utf-8')
                cred_dict = json.loads(cred_json)
                cred = credentials.Certificate(cred_dict)
                print("✓ Loaded Firebase credentials from environment variable")
            except Exception as e:
                print(f"⚠ Warning: Could not decode FIREBASE_CREDENTIALS_JSON: {e}")
        
        # Option 3: Use default credentials (for GCP environments)
        if not cred:
            try:
                cred = credentials.ApplicationDefault()
                print("✓ Using default Firebase credentials (GCP environment)")
            except Exception as e:
                print(f"⚠ Warning: Could not use default credentials: {e}")
        
        if not cred:
            raise Exception(
                "Firebase credentials not found. Please provide either:\n"
                "  1. FIREBASE_CREDENTIALS_PATH pointing to a service account JSON file, or\n"
                "  2. FIREBASE_CREDENTIALS_JSON with base64 encoded JSON, or\n"
                "  3. Set up Application Default Credentials in GCP environment"
            )
        
        # Initialize Firebase app
        firebase_admin.initialize_app(cred)
        db = firestore.client()
        print("✓ Firebase Firestore initialized successfully")
        return db
        
    except Exception as e:
        print(f"⚠ Warning: Could not initialize Firebase: {e}")
        print("  The application will start, but database features will not work.")
        print("  To fix:")
        print("    1. Go to Firebase Console > Project Settings > Service Accounts")
        print("    2. Click 'Generate New Private Key' to download credentials JSON")
        print("    3. Set FIREBASE_CREDENTIALS_PATH in backend/.env to point to the JSON file")
        db = None
        return None


def get_db() -> firestore.Client:
    """Dependency for getting Firestore client"""
    if db is None:
        raise Exception("Firestore is not configured. Please set up Firebase credentials in .env")
    return db


async def init_db():
    """Initialize database (Firestore)"""
    init_firebase()
