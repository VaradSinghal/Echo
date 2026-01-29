import pytest

# Mocking the current, failing FeedbackProcessor
# This class simulates the existing system's behavior where it accepts
# all feedback and processes it without distinguishing social messages
# from actionable product feedback.
class FeedbackProcessor:
    def process_feedback(self, message: str) -> dict:
        # In the current, problematic system, all messages are accepted
        # and treated as general inquiries, implicitly considered actionable
        # for product development due to lack of specific handling.
        return {
            "status": "accepted",
            "category": "general_inquiry", # The system currently defaults to this category
            "is_actionable_for_product_dev": True, # The system currently assumes all accepted feedback is actionable
            "message": message
        }