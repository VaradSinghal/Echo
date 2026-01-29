import re
import datetime

class FeedbackProcessor:
    """
    Processes incoming user feedback, categorizing it and determining its actionability
    for product development based on explicit category or content analysis.
    """

    # Keywords and patterns to identify social/congratulatory messages
    SOCIAL_KEYWORDS = [
        "congratulations", "congrats", "kudos", "great job", "well done",
        "awesome", "amazing", "fantastic", "superb", "thank you", "thanks",
        "appreciate", "cheers", "bravo"
    ]
    # Specific names or common social targets, like "Jay" from the issue description
    SOCIAL_TARGETS = ["jay", "team", "everyone"]
    # Emojis indicating social appreciation (using common unicode representations)
    SOCIAL_EMOJIS = ["🎉", "👏", "🙌", "👍", "🥳", "✨"]

    def _detect_social_intent(self, message: str) -> bool:
        """
        Analyzes the message content to detect social or congratulatory intent.
        """
        message_lower = message.lower()

        # Check for social keywords
        if any(keyword in message_lower for keyword in self.SOCIAL_KEYWORDS):
            return True
        
        # Check for specific social targets
        if any(target in message_lower for target in self.SOCIAL_TARGETS):
            return True

        # Check for social emojis
        if any(emoji in message for emoji in self.SOCIAL_EMOJIS):
            return True
            
        # A simple regex pattern for "Congrats [Name]" or "Congratulations [Name]"
        if re.search(r"(congrats|congratulations)\s+\w+", message_lower):
            return True

        return False

    def process_feedback(self, message: str, category: str = None) -> dict:
        """
        Processes a feedback message, assigning a category and determining if it's
        actionable for product development.

        Args:
            message (str): The raw feedback message from the user.
            category (str, optional): An optional explicit category provided by the user
                                      (e.g., from a dropdown in the UI). Defaults to None.

        Returns:
            dict: A dictionary containing the processing result, including status,
                  assigned category, and actionability flag.
        """
        if not message:
            return {
                "status": "rejected",
                "reason": "Message cannot be empty",
                "category": "invalid",
                "is_actionable_for_product_dev": False,
                "message": message
            }

        detected_category = category

        # If no explicit category is provided, try to infer it based on content
        if detected_category is None:
            if self._detect_social_intent(message):
                detected_category = "social_kudos"
            else:
                # Default for messages that are not explicitly categorized and not social
                detected_category = "general_inquiry"

        # Determine if the feedback is actionable for product development.
        # Social messages are generally not actionable for product development directly.
        # Other categories like 'bug_report', 'feature_request', 'general_inquiry' are.
        # 'other_social' is included as a potential category if the UI offers it.
        is_actionable = detected_category not in ["social_kudos", "other_social"]

        return {
            "status": "accepted",
            "category": detected_category,
            "is_actionable_for_product_dev": is_actionable,
            "message": message
        }
