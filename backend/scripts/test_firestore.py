
import firebase_admin
from firebase_admin import credentials, firestore
import os

def test_firestore():
    print("Testing Firestore connection...")
    cred_path = "firebase-credentials.json"
    if not os.path.exists(cred_path):
        print(f"Error: {cred_path} not found")
        return
    
    cred = credentials.Certificate(cred_path)
    print("Creds loaded.")
    firebase_admin.initialize_app(cred)
    print("Firebase app initialized.")
    db = firestore.client()
    print("Firestore client created.")
    
    # Try a simple query
    try:
        collections = db.collections()
        print(f"Successfully connected! Found {len(list(collections))} collections.")
    except Exception as e:
        print(f"Error querying Firestore: {e}")

if __name__ == "__main__":
    test_firestore()
