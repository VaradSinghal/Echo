import google.generativeai as genai
from app.core.config import settings
from typing import List, Dict, Optional
import json

class AIClassifierService:
    def __init__(self):
        if settings.ACTIVE_GEMINI_KEY:
            genai.configure(api_key=settings.ACTIVE_GEMINI_KEY)
            self.model = genai.GenerativeModel(settings.SYNTHESIS_MODEL)
        else:
            print("[WARN] GEMINI_API_KEY not found. AI classification will be disabled.")
            self.model = None

    async def classify_suggestions(self, comments: List[Dict]) -> List[Dict]:
        """
        Filters a list of comments, returning only those that contain 
        actionable suggestions, feature requests, or improvements.
        """
        if not self.model or not comments:
            return comments

        # Prepare comments for batch classification to save tokens/time
        # We'll use a specific prompt to get a JSON list of indices that are suggestions
        comments_text = ""
        for i, c in enumerate(comments):
            comments_text += f"[{i}] {c.get('text', '')}\n"

        prompt = f"""
        You are an AI product manager. Analyze the following list of comments from social media about a software product.
        Identify which ones contain actionable suggestions, feature requests, bug reports, or constructive improvements.
        Ignore general praise (e.g., "Great job!", "Congratulation"), spam, or irrelevant chatter.

        Return a JSON object with a single key "suggestion_indices" containing an array of integers representing the indices of the comments that are actionable suggestions.

        Comments:
        {comments_text}

        JSON Response:
        """

        retry_count = 0
        max_retries = 3
        
        while retry_count < max_retries:
            try:
                response = await self.model.generate_content_async(
                    prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=0.1,
                        max_output_tokens=1000,
                    )
                )
                # Find JSON in response
                text = response.text
                start = text.find('{')
                end = text.rfind('}') + 1
                if start != -1 and end != -1:
                    result = json.loads(text[start:end])
                    indices = result.get("suggestion_indices", [])
                    
                    filtered_comments = [comments[i] for i in indices if i < len(comments)]
                    print(f"✓ AI Filtered {len(comments)} -> {len(filtered_comments)} actionable suggestions")
                    return filtered_comments
                else:
                    print("⚠ AI Classifier could not parse response. Returning all comments.")
                    return comments
            except Exception as e:
                if "429" in str(e) or "quota" in str(e).lower():
                    retry_count += 1
                    wait_time = retry_count * 10
                    print(f"⚠ AI API Rate limited (429). Retrying in {wait_time}s... ({retry_count}/{max_retries})")
                    import asyncio
                    await asyncio.sleep(wait_time)
                else:
                    print(f"✗ AI Classification failed: {e}. Returning all comments.")
                    return comments
        
        print("✗ Max retries reached for AI classification. Returning all comments.")
        return comments


# Singleton instance
ai_classifier = AIClassifierService()
