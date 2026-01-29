# src/constants.py

SYSTEM_USER_ID = 0
SYSTEM_USERNAME = "System"
REACTION_TYPE_LIKE = "like"

# Keywords and emojis used by SentimentAnalyzerService to detect congratulatory messages
CONGRATULATORY_KEYWORDS = [
    'congratulations', 'congrats', 'bravo', 'well done', 'awesome', 'amazing',
    'great job', 'fantastic', 'superb', 'hooray', 'yay', 'kudos', 'props'
]
CONGRATULATORY_EMOJIS = [
    '🎉', '👏', '🥳', '🙌', '👍', '✨', '💯'
]
