"""
Signal Prioritization Service
Computes priority scores and filters low-signal feedback
"""
from typing import List
from sqlalchemy.orm import Session
from app.models.social_feedback import SocialFeedback
from app.models.enums import FeedbackStatus
from app.core.config import settings


class PrioritizationService:
    def __init__(self):
        self.reply_weight = settings.PRIORITIZATION_REPLY_WEIGHT
        self.like_weight = settings.PRIORITIZATION_LIKE_WEIGHT
        self.repost_weight = settings.PRIORITIZATION_REPOST_WEIGHT
        self.min_score = settings.PRIORITIZATION_MIN_SCORE

    def calculate_priority_score(self, feedback: SocialFeedback) -> float:
        """
        Calculate priority score for feedback
        
        Formula: score = (reply_count * 10) + (likes * 2) + (reposts * 5)
        
        Args:
            feedback: SocialFeedback object
        
        Returns:
            Priority score (float)
        """
        score = (
            feedback.replies * self.reply_weight +
            feedback.likes * self.like_weight +
            feedback.reposts * self.repost_weight
        )
        
        # Bonus for having images/screenshots (indicates detailed feedback)
        if feedback.image_urls or feedback.screenshot_urls:
            score += 5
        
        # Bonus for longer text (more detailed feedback)
        if feedback.text:
            word_count = len(feedback.text.split())
            if word_count > 50:
                score += 3
            elif word_count > 20:
                score += 1
        
        return score

    def is_high_priority(self, feedback: SocialFeedback) -> bool:
        """
        Check if feedback meets minimum priority threshold
        
        Args:
            feedback: SocialFeedback object
        
        Returns:
            True if high priority, False otherwise
        """
        score = self.calculate_priority_score(feedback)
        return score >= self.min_score

    def is_spam(self, feedback: SocialFeedback) -> bool:
        """
        Basic spam detection
        
        Args:
            feedback: SocialFeedback object
        
        Returns:
            True if likely spam, False otherwise
        """
        if not feedback.text:
            return False
        
        text_lower = feedback.text.lower()
        
        # Spam indicators
        spam_keywords = [
            "buy now", "click here", "free money", "guaranteed",
            "act now", "limited time", "winner", "congratulations you won"
        ]
        
        # Check for excessive links
        link_count = text_lower.count("http") + text_lower.count("www.")
        if link_count > 3:
            return True
        
        # Check for spam keywords
        for keyword in spam_keywords:
            if keyword in text_lower:
                return True
        
        # Check for very short text with high engagement (suspicious)
        if len(feedback.text) < 10 and (feedback.likes + feedback.reposts) > 100:
            return True
        
        return False

    def is_duplicate(self, feedback: SocialFeedback, existing_feedback: List[SocialFeedback]) -> bool:
        """
        Check if feedback is a duplicate
        
        Args:
            feedback: SocialFeedback object to check
            existing_feedback: List of existing feedback to compare against
        
        Returns:
            True if duplicate, False otherwise
        """
        if not feedback.text:
            return False
        
        feedback_text_normalized = feedback.text.lower().strip()
        
        for existing in existing_feedback:
            if not existing.text:
                continue
            
            existing_text_normalized = existing.text.lower().strip()
            
            # Exact match
            if feedback_text_normalized == existing_text_normalized:
                return True
            
            # Very similar (90%+ similarity)
            similarity = self._text_similarity(feedback_text_normalized, existing_text_normalized)
            if similarity > 0.9:
                return True
        
        return False

    def _text_similarity(self, text1: str, text2: str) -> float:
        """
        Simple text similarity using word overlap
        
        Args:
            text1: First text
            text2: Second text
        
        Returns:
            Similarity score between 0 and 1
        """
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0

    async def prioritize_feedback(
        self,
        feedback_list: List[SocialFeedback],
        db: Session
    ) -> List[SocialFeedback]:
        """
        Prioritize and filter feedback
        
        Args:
            feedback_list: List of SocialFeedback objects
            db: Database session
        
        Returns:
            List of high-priority, non-spam, non-duplicate feedback
        """
        processed = []
        seen_feedback = []
        
        for feedback in feedback_list:
            # Calculate priority score
            score = self.calculate_priority_score(feedback)
            feedback.priority_score = score
            
            # Check if spam
            if self.is_spam(feedback):
                feedback.status = FeedbackStatus.IGNORED
                db.commit()
                continue
            
            # Check if duplicate
            if self.is_duplicate(feedback, seen_feedback):
                feedback.status = FeedbackStatus.IGNORED
                db.commit()
                continue
            
            # Check if high priority
            if not self.is_high_priority(feedback):
                feedback.status = FeedbackStatus.IGNORED
                db.commit()
                continue
            
            # Mark as processing
            feedback.status = FeedbackStatus.PROCESSING
            db.commit()
            
            processed.append(feedback)
            seen_feedback.append(feedback)
        
        return processed
