class FeedbackSystem:
    def get_feedback_prompt(self) -> str:
        """
        Returns the current feedback prompt.
        This prompt is intentionally generic, as described in the issue.
        """
        return "Share your thoughts!"

    def submit_feedback(self, user_input: str) -> dict:
        """
        Simulates a user submitting feedback.
        In the problematic system, it simply records the feedback without
        sophisticated analysis for actionability or specificity.
        It might only detect broad sentiment.
        """
        # A very basic sentiment detection, but no actionability check for specificity.
        generic_positive_keywords = ["congratulations", "congrats", "great job", "awesome", "good work", "👏👏"]
        is_generic_positive = any(kw in user_input.lower() for kw in generic