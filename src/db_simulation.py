# src/db_simulation.py

import time
from typing import List, Dict, Optional

# In-memory "databases" to simulate persistence
users_db: List[Dict] = []
comments_db: List[Dict] = []
reactions_db: List[Dict] = []

# Global counters for simulating auto-incrementing IDs
next_user_id = 1 # Regular user IDs start from 1
next_comment_id = 1
next_reaction_id = 1

def reset_dbs():
    """Resets all simulated databases and ID counters."""
    global users_db, comments_db, reactions_db, next_user_id, next_comment_id, next_reaction_id
    users_db = []
    comments_db = []
    reactions_db = []
    next_user_id = 1
    next_comment_id = 1
    next_reaction_id = 1

def add_user(username: str, email: str, user_id: Optional[int] = None) -> Dict:
    """Adds a user to the simulated database."""
    global next_user_id
    if user_id is None:
        user_id = next_user_id
        next_user_id += 1
    user = {
        "id": user_id,
        "username": username,
        "email": email,
        "created_at": time.time(),
        "updated_at": time.time()
    }
    users_db.append(user)
    return user

def get_user_by_id(user_id: int) -> Optional[Dict]:
    """Retrieves a user by their ID from the simulated database."""
    return next((u for u in users_db if u["id"] == user_id), None)

def add_comment(user_id: int, text: str) -> Dict:
    """Adds a comment to the simulated database."""
    global next_comment_id
    comment = {
        "id": next_comment_id,
        "user_id": user_id,
        "text": text,
        "created_at": time.time(),
        "updated_at": time.time()
    }
    comments_db.append(comment)
    next_comment_id += 1
    return comment

def get_comment_by_id(comment_id: int) -> Optional[Dict]:
    """Retrieves a comment by its ID from the simulated database."""
    return next((c for c in comments_db if c["id"] == comment_id), None)

def add_reaction(comment_id: int, user_id: int, reaction_type: str) -> Dict:
    """Adds a reaction to the simulated database."""
    global next_reaction_id
    reaction = {
        "id": next_reaction_id,
        "comment_id": comment_id,
        "user_id": user_id,
        "reaction_type": reaction_type,
        "created_at": time.time()
    }