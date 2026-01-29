import datetime
import uuid
from typing import List, Optional

class KudosMessage:
    """
    Represents a single kudos or appreciation message.
    """
    def __init__(
        self, 
        sender_id: str, 
        message_content: str, 
        recipient: Optional[str] = None, 
        id: Optional[str] = None, 
        created_at: Optional[datetime.datetime] = None
    ):
        self.id = id if id else str(uuid.uuid4())
        self.sender_id = sender_id
        self.message_content = message_content
        self.recipient = recipient  # Could be a username, a team, or a general mention like 'Jay'
        self.created_at = created_at if created_at else datetime.datetime.now(datetime.timezone.utc)

    def to_dict(self) -> dict:
        """
        Converts the KudosMessage object to a dictionary for serialization.
        """
        return {
            "id": self.id,
            "sender_id": self.sender_id,
            "message_content": self.message_content,
            "recipient": self.recipient,
            "created_at": self.created_at.isoformat() # ISO 8601 format for datetime
        }