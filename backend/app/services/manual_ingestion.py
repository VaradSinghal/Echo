"""
Manual Ingestion Service
Direct feedback submission without external API dependencies
"""
from typing import Dict, List, Optional
from datetime import datetime
import uuid
from app.core.config import settings
from app.models.enums import FeedbackStatus, Platform
from app.db.repositories import social_feedback_repo
from app.services.embedding import EmbeddingService


class ManualIngestionService:
    """
    Service for manually submitting feedback.
    
    This allows developers to directly input user feedback
    without requiring any social media API integration.
    Useful for:
    - Email feedback
    - Direct user messages
    - Support tickets
    - Testing the pipeline
    """
    
    def __init__(self):
        self.embedding_service = None
    
    def _get_embedding_service(self) -> EmbeddingService:
        """Lazy load embedding service"""
        if not self.embedding_service:
            self.embedding_service = EmbeddingService()
        return self.embedding_service
    
    def submit_feedback(
        self,
        text: str,
        repo_full_name: str,
        author: Optional[str] = None,
        source: Optional[str] = None,
        priority_score: Optional[float] = None,
        image_urls: Optional[List[str]] = None,
        generate_embedding: bool = True
    ) -> Dict:
        """
        Submit manual feedback
        
        Args:
            text: The feedback text
            repo_full_name: Repository to associate with (e.g., "owner/repo")
            author: Optional author name
            source: Optional source description (e.g., "email", "discord", "support ticket")
            priority_score: Optional manual priority score (auto-calculated if not provided)
            image_urls: Optional list of screenshot/image URLs
            generate_embedding: Whether to generate embedding immediately
        
        Returns:
            Saved feedback dictionary with ID
        """
        if not text or not text.strip():
            raise ValueError("Feedback text cannot be empty")
        
        # Generate unique IDs
        feedback_id = str(uuid.uuid4())
        
        # Auto-calculate priority if not provided
        # Manual feedback gets a base score, adjusted by text length and presence of images
        if priority_score is None:
            priority_score = 10.0  # Base score for manual submission
            # Longer, more detailed feedback is often more valuable
            if len(text) > 200:
                priority_score += 5
            if len(text) > 500:
                priority_score += 5
            # Screenshots are valuable
            if image_urls and len(image_urls) > 0:
                priority_score += 10
        
        feedback_data = {
            "platform": Platform.MANUAL.value,
            "post_id": f"manual_{datetime.utcnow().strftime('%Y%m%d')}",
            "reply_id": feedback_id,
            "author_id": author or "anonymous",
            "author_username": author or "Anonymous User",
            "text": text.strip(),
            "image_urls": image_urls or [],
            "screenshot_urls": image_urls or [],
            "likes": 0,
            "replies": 0,
            "reposts": 0,
            "views": 0,
            "priority_score": priority_score,
            "status": FeedbackStatus.PENDING.value,
            "raw_json": {
                "source": source or "manual_input",
                "submitted_at": datetime.utcnow().isoformat(),
            },
            "created_at": datetime.utcnow(),
            "repo_full_name": repo_full_name,
            "source_url": None,
        }
        
        # Save to database
        feedback_id = social_feedback_repo.create(feedback_data)
        feedback_data["id"] = feedback_id
        
        # Generate embedding if requested
        if generate_embedding:
            try:
                embedding_svc = self._get_embedding_service()
                embedding = embedding_svc.generate_embedding(text)
                if embedding:
                    social_feedback_repo.update(feedback_id, {
                        "embedding": embedding,
                        "has_embedding": True
                    })
                    feedback_data["has_embedding"] = True
            except Exception as e:
                print(f"[WARN] Failed to generate embedding for manual feedback: {e}")
        
        print(f"[OK] Manual feedback submitted: {feedback_id}")
        return feedback_data
    
    def submit_batch(
        self,
        feedbacks: List[Dict],
        repo_full_name: str,
        generate_embeddings: bool = True
    ) -> List[Dict]:
        """
        Submit multiple feedback items in batch
        
        Args:
            feedbacks: List of feedback dicts with 'text' and optional 'author', 'source'
            repo_full_name: Repository to associate with
            generate_embeddings: Whether to generate embeddings
        
        Returns:
            List of saved feedback dictionaries
        """
        saved_items = []
        
        for item in feedbacks:
            text = item.get("text")
            if not text:
                continue
            
            try:
                saved = self.submit_feedback(
                    text=text,
                    repo_full_name=repo_full_name,
                    author=item.get("author"),
                    source=item.get("source"),
                    priority_score=item.get("priority_score"),
                    image_urls=item.get("image_urls"),
                    generate_embedding=generate_embeddings
                )
                saved_items.append(saved)
            except Exception as e:
                print(f"[WARN] Failed to submit feedback: {e}")
        
        print(f"[OK] Batch submitted {len(saved_items)} manual feedback items")
        return saved_items
    
    def import_from_csv(
        self,
        csv_content: str,
        repo_full_name: str,
        text_column: str = "text",
        author_column: Optional[str] = "author",
        delimiter: str = ","
    ) -> List[Dict]:
        """
        Import feedback from CSV content
        
        Args:
            csv_content: CSV string content
            repo_full_name: Repository to associate with
            text_column: Name of column containing feedback text
            author_column: Optional name of column containing author
            delimiter: CSV delimiter
        
        Returns:
            List of saved feedback dictionaries
        """
        import csv
        from io import StringIO
        
        reader = csv.DictReader(StringIO(csv_content), delimiter=delimiter)
        feedbacks = []
        
        for row in reader:
            text = row.get(text_column)
            if text:
                feedbacks.append({
                    "text": text,
                    "author": row.get(author_column) if author_column else None,
                    "source": "csv_import"
                })
        
        return self.submit_batch(feedbacks, repo_full_name)


# Singleton instance
manual_service = ManualIngestionService()
