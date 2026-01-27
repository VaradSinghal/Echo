import pytest

# This class simulates the core logic of a feedback channel for the purpose of testing.
# In a real application, this logic would likely reside within a service or utility module.
# For these failing tests, we include it directly to make the test self-contained
# and demonstrate the expected behavior detection.
class FeedbackChannel:
    def __init__(self):
        self.messages = []

    def submit_feedback(self, message: str):
        """Simulates a user submitting a message to the feedback channel."""
        self.messages.append(message)

    def get_all_messages(self) -> list[str]:
        """Returns all messages currently in the channel."""
        return self.messages

    def has_actionable_feedback(self) -> bool:
        """
        Determines if the channel contains any messages that can be considered
        actionable for product development (e.g., bug reports, feature requests).
        This is a simplified heuristic for the test.
        """
        actionable_keywords = [
            "bug", "feature", "improve", "error", "issue", "suggestion", "fix",
            "problem", "request", "slow", "crash", "broken"
        ]
        for msg in self.messages:
            if any(keyword in msg.lower() for keyword in actionable_keywords):
                return True
        return False

    def has_non_actionable_congratulatory_feedback(self) -> bool:
        """
        Determines if the channel contains messages that are primarily
        congratulatory or general positive engagement, and are not actionable
        for product development.
        """
        congratulatory_patterns = [
            "congratulations", "congrats", "👏👏", "🎉", "jay", "awesome", "great job"
        ]
        
        for msg in self.messages:
            is_congratulatory = any(pattern in msg.lower() for pattern in congratulatory_patterns)
            is_actionable = self._is_message_actionable(msg)
            
            # A message is considered non-actionable congratulatory if it matches
            # a congratulatory pattern AND does NOT contain actionable keywords.
            if is_congratulatory and not is_actionable:
                return True
        return False

    def _is_message_actionable(self, message: str) -> bool:
        """Helper to check if a single message contains actionable keywords."""
        actionable_keywords = [
            "bug", "feature", "improve", "error", "issue", "suggestion", "fix",
            "problem", "request", "slow", "crash", "broken"
        ]
        return any(keyword in message.lower() for keyword in actionable_keywords)


# --- Failing Tests to Reproduce the Issue ---

def test_feedback_channel_should_not_receive_non_actionable_congratulations():
    """
    This test verifies that the feedback channel should NOT be primarily receiving
    non-actionable congratulatory messages.
    
    It is designed to FAIL to reproduce the described issue:
    The channel *is* receiving such messages, so the assertion that it *shouldn't*
    will fail.
    """
    channel = FeedbackChannel()

    # Simulate the actual problematic messages described in the issue
    channel.submit_feedback("Congratulations Jay!")
    channel.submit_feedback("Congratulations Jay!🎉")
    channel.submit_feedback("Congrats")
    channel.submit_feedback("👏👏")

    # EXPECTED BEHAVIOR: The channel should NOT contain non-actionable congratulatory feedback.
    # ACTUAL BEHAVIOR (due to the issue): It DOES contain such feedback.
    # Therefore, this assertion will fail, reproducing the issue.
    assert not channel.has_non_actionable_congratulatory_feedback(), \
        "FAILING: The feedback channel is currently receiving non-actionable congratulatory messages, which is the issue being reported."

def test_feedback_channel_should_contain_actionable_feedback():
    """
    This test verifies that the feedback channel should contain actionable feedback
    for product development.

    It is designed to FAIL to reproduce the described issue:
    The channel *is not* receiving actionable feedback, so the assertion that it *should*
    will fail.
    """
    channel = FeedbackChannel()

    # Simulate the actual problematic messages described in the issue
    channel.submit_feedback("Congratulations Jay!")
    channel.submit_feedback("Congratulations Jay!🎉")
    channel.submit_feedback("Congrats")
    channel.submit_feedback("👏👏")

    # EXPECTED BEHAVIOR: The channel should contain at least one actionable feedback message.
    # ACTUAL BEHAVIOR (due to the issue): It only contains non-actionable messages.
    # Therefore, this assertion will fail, reproducing the issue.
    assert channel.has_actionable_feedback(), \
        "FAILING: The feedback channel does not contain any actionable feedback, indicating it's filled with off-topic messages."
