"""
Signal Prioritization Service
Computes priority scores and filters low-signal feedback
"""
from typing import List, Dict
from app.models.enums import FeedbackStatus
from app.core.config import settings
from app.db.repositories import social_feedback_repo


class PrioritizationService:
    def __init__(self):
        self.reply_weight = settings.PRIORITIZATION_REPLY_WEIGHT
        self.like_weight = settings.PRIORITIZATION_LIKE_WEIGHT
        self.repost_weight = settings.PRIORITIZATION_REPOST_WEIGHT
        self.min_score = settings.PRIORITIZATION_MIN_SCORE

    def calculate_priority_score(self, feedback: Dict) -> float:
        """
        Calculate priority score for feedback
        
        Formula: score = (reply_count * 10) + (likes * 2) + (reposts * 5)
        
        Args:
            feedback: Feedback dictionary
        
        Returns:
            Priority score (float)
        """
        score = (
            feedback.get("replies", 0) * self.reply_weight +
            feedback.get("likes", 0) * self.like_weight +
            feedback.get("reposts", 0) * self.repost_weight
        )
        
        # Bonus for having images/screenshots (indicates detailed feedback)
        if feedback.get("image_urls") or feedback.get("screenshot_urls"):
            score += 5
        
        # Bonus for longer text (more detailed feedback)
        text = feedback.get("text")
        if text:
            word_count = len(text.split())
            if word_count > 50:
                score += 3
            elif word_count > 20:
                score += 1
        
        return score

    def is_high_priority(self, feedback: Dict) -> bool:
        """
        Check if feedback meets minimum priority threshold
        
        Args:
            feedback: Feedback dictionary
        
        Returns:
            True if high priority, False otherwise
        """
        score = self.calculate_priority_score(feedback)
        return score >= self.min_score

    def is_spam(self, feedback: Dict) -> bool:
        """
        Basic spam detection
        
        Args:
            feedback: Feedback dictionary
        
        Returns:
            True if likely spam, False otherwise
        """
        text = feedback.get("text")
        if not text:
            return False
        
        text_lower = text.lower()
        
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
        if len(text) < 10 and (feedback.get("likes", 0) + feedback.get("reposts", 0)) > 100:
            return True
        
        return False

    def is_duplicate(self, feedback: Dict, existing_feedback: List[Dict]) -> bool:
        """
        Check if feedback is a duplicate
        
        Args:
            feedback: Feedback dictionary to check
            existing_feedback: List of existing feedback dictionaries to compare against
        
        Returns:
            True if duplicate, False otherwise
        """
        text = feedback.get("text")
        if not text:
            return False
        
        feedback_text_normalized = text.lower().strip()
        
        for existing in existing_feedback:
            existing_text = existing.get("text")
            if not existing_text:
                continue
            
            existing_text_normalized = existing_text.lower().strip()
            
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
        feedback_list: List[Dict]
    ) -> List[Dict]:
        """
        Prioritize and filter feedback
        
        Args:
            feedback_list: List of feedback dictionaries
        
        Returns:
            List of high-priority, non-spam, non-duplicate feedback
        """
        processed = []
        seen_feedback = []
        
        for feedback in feedback_list:
            # Calculate priority score
            score = self.calculate_priority_score(feedback)
            feedback["priority_score"] = score
            
            # Check if spam
            if self.is_spam(feedback):
                social_feedback_repo.update(feedback["id"], {
                    "status": FeedbackStatus.IGNORED.value,
                    "priority_score": score
                })
                continue
            
            # Check if duplicate
            if self.is_duplicate(feedback, seen_feedback):
                social_feedback_repo.update(feedback["id"], {
                    "status": FeedbackStatus.IGNORED.value,
                    "priority_score": score
                })
                continue
            
            # Check if high priority
            if not self.is_high_priority(feedback):
                social_feedback_repo.update(feedback["id"], {
                    "status": FeedbackStatus.IGNORED.value,
                    "priority_score": score
                })
                continue
            
            # Mark as processing
            social_feedback_repo.update(feedback["id"], {
                "status": FeedbackStatus.PROCESSING.value,
                "priority_score": score
            })
            feedback["status"] = FeedbackStatus.PROCESSING.value
            
            processed.append(feedback)
            seen_feedback.append(feedback)
        
        return processed
