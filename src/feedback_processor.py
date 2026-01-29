import re

class FeedbackProcessor:
    """
    A class to process incoming text feedback, classify it, and suggest appropriate actions.
    This simulates the backend logic for handling feedback based on the provided plan.
    """

    def __init__(self, product_feedback_url: str, alternative_channel_url: str):
        self.product_feedback_url = product_feedback_url
        self.alternative_channel_url = alternative_channel_url

        # Keywords for identifying different types of feedback
        # Using raw strings for regex patterns
        self.jay_congrats_keywords = [
            r"congratulations\s+jay",
            r"congrats\s+jay",
            r"jay\s+congrats",
            r"jay\s+congratulations",
            r"jay\s*!+", # "Jay!" or "Jay!!!"
            r"🎉",
            r"👏+" # One or more clap emojis
        ]
        self.general_praise_keywords = [
            r"congratulations",
            r"congrats",
            r"great job",
            r"awesome",
            r"amazing",
            r"love it",
            r"thank you",
            r"thanks",
            r"well done",
            r"good work",
            r"superb",
            r"excellent",
            r"fantastic",
            r"brilliant"
        ]
        # Exclude common words that might be part of product feedback if found alone
        # For this simple classifier, we'll keep them as is, as the 'jay_congrats' takes precedence.
        # The current list is already quite specific to praise.

        # Response templates based on the detailed plan
        self.response_templates = {
            "jay_congrats": (
                "Thank you for sharing your positive energy! We're so proud of Jay too! 🎉 "
                "If you have specific feedback about the product (bugs, features), please use "
                f"our Product Feedback channel: {self.product_feedback_url}. "
                "For general praise and shout-outs like this, feel free to post them in "
                f"our Community Shoutouts & General Praise channel: {self.alternative_channel_url}!"
            ),
            "general_praise": (
                "Thanks for the kind words! We appreciate your support. "
                "For specific product ideas, please use our Product Feedback channel: "
                f"{self.product_feedback_url}. "
                "For general sentiments, our Community Shoutouts & General Praise channel: "
                f"{self.alternative_channel_url} is a great spot!"
            ),
            "product_feedback": (
                "Thank you for your valuable product feedback! We've received your message "
                "and will review it for potential improvements. "
                "If you have further product-specific insights, please continue to use "
                f"this channel: {self.product_feedback_url}."
            )
        }

    def _match_keywords(self, text: str, keywords: list) -> bool:
        """Helper to check if any keyword (regex pattern) matches the text (case-insensitive)."""
        text_lower = text.lower()
        for keyword_pattern in keywords:
            if re.search(keyword_pattern, text_lower):
                return True
        return False

    def classify_feedback(self, feedback_text: str) -> dict:
        """
        Classifies the given feedback text into categories:
        'jay_congrats', 'general_praise', or 'product_feedback'.
        Returns a dictionary with classification, a descriptive message, an action, and a suggested response.
        """
        if not isinstance(feedback_text, str) or not feedback_text.strip():
            return {
                "type": "invalid",
                "message": "Feedback text cannot be empty or just whitespace.",
                "action": "Prompt user for valid input.",
                "suggested_response": "Please provide some feedback."
            }

        # Check for Jay congratulations first (most specific and highest priority based on the issue)
        if self._match_keywords(feedback_text, self.jay_congrats_keywords):
            return {
                "type": "jay_congrats",
                "message": "This appears to be a congratulatory message for Jay.",
                "action": "Redirect to alternative channel or respond with template.",
                "suggested_response": self.response_templates["jay_congrats"]
            }

        # Check for general praise
        if self._match_keywords(feedback_text, self.general_praise_keywords):
            return {
                "type": "general_praise",
                "message": "This appears to be general positive sentiment.",
                "action": "Redirect to alternative channel or respond with template.",
                "suggested_response": self.response_templates["general_praise"]
            }

        # If neither of the above, assume it's actionable product feedback
        return {
            "type": "product_feedback",
            "message": "This appears to be actionable product feedback.",
            "action": "Process as product feedback.",
            "suggested_response": self.response_templates["product_feedback"]
        }
