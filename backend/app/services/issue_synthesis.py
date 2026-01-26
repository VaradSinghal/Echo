"""
Issue Synthesis Service
Generates structured GitHub issues from feedback clusters using Google Gemini
"""
from typing import List, Dict
import google.generativeai as genai
from app.core.config import settings
from app.models.enums import ClusterStatus
from app.db.repositories import feedback_cluster_repo
import json


class IssueSynthesisService:
    def __init__(self):
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.model_name = settings.SYNTHESIS_MODEL
        else:
            self.model_name = None

    async def synthesize_issue(
        self,
        cluster: Dict,
        feedback_list: List[Dict]
    ) -> Dict:
        """
        Synthesize a GitHub issue from a feedback cluster
        """
        if not self.model_name:
            return self._create_fallback_issue(cluster, feedback_list)

        # Prepare context for AI
        feedback_texts = [f.get("text") for f in feedback_list if f.get("text")]
        representative_quotes = feedback_texts[:5]  # Top 5 quotes
        
        image_urls = []
        for feedback in feedback_list:
            image_urls.extend(feedback.get("image_urls") or [])
            image_urls.extend(feedback.get("screenshot_urls") or [])
        
        # Build prompt
        prompt = self._build_synthesis_prompt(
            feedback_texts,
            representative_quotes,
            image_urls,
            cluster.get("total_engagement", 0)
        )
        
        # Generate issue using Gemini
        try:
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=1000,
                )
            )
            
            result_text = response.text
            
            # Parse structured response
            issue_data = self._parse_issue_response(result_text)
            
            # Update cluster with synthesized data
            feedback_cluster_repo.update(cluster["id"], {
                "issue_title": issue_data.get("title", ""),
                "issue_description": issue_data.get("description", ""),
                "expected_behavior": issue_data.get("expected_behavior", ""),
                "actual_behavior": issue_data.get("actual_behavior", ""),
                "representative_quotes": representative_quotes[:3],
                "referenced_screenshots": image_urls[:5],
                "probable_affected_files": issue_data.get("affected_files", []),
                "status": ClusterStatus.ISSUE_SYNTHESIZED.value
            })
            
            return issue_data
        
        except Exception as e:
            print(f"Error synthesizing issue with Gemini: {e}")
            # Fallback: create basic issue
            return self._create_fallback_issue(cluster, feedback_list)

    def _build_synthesis_prompt(
        self,
        feedback_texts: List[str],
        quotes: List[str],
        image_urls: List[str],
        engagement: int
    ) -> str:
        """Build prompt for issue synthesis"""
        prompt = f"""Analyze the following user feedback and create a structured GitHub issue.

User Feedback (Total: {len(feedback_texts)} responses, {engagement} total engagement):
{chr(10).join(f'- "{text}"' for text in quotes[:10])}

"""
        
        if image_urls:
            prompt += f"Images/Screenshots: {len(image_urls)} provided\n\n"
        
        prompt += """Please provide a structured response in the following JSON format:
{
  "title": "Clear, concise issue title (max 80 chars)",
  "description": "Detailed problem description",
  "expected_behavior": "What users expected to happen",
  "actual_behavior": "What actually happened",
  "affected_files": ["probable/file/path.js", "another/file.py"],
  "priority": "high|medium|low",
  "labels": ["bug", "enhancement", etc.]
}

Focus on:
1. The actual user problem, not implementation
2. Clear, actionable description
3. Representative user quotes
4. Probable code locations (if inferable)
"""
        
        return prompt

    def _parse_issue_response(self, response_text: str) -> Dict:
        """Parse AI response into structured issue data"""
        try:
            # Try to extract JSON from response
            # Handle cases where response includes markdown code blocks
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            else:
                # Try to find JSON object
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                json_text = response_text[json_start:json_end]
            
            issue_data = json.loads(json_text)
            return issue_data
        
        except Exception as e:
            print(f"Error parsing issue response: {e}")
            # Return fallback structure
            return {
                "title": "User Feedback Issue",
                "description": response_text,
                "expected_behavior": "",
                "actual_behavior": "",
                "affected_files": [],
                "priority": "medium",
                "labels": []
            }

    def _create_fallback_issue(
        self,
        cluster: Dict,
        feedback_list: List[Dict]
    ) -> Dict:
        """Create a basic issue when AI synthesis fails"""
        first_feedback = feedback_list[0] if feedback_list else None
        
        return {
            "title": f"User Feedback: {first_feedback.get('text', '')[:50] if first_feedback and first_feedback.get('text') else 'Issue'}"[:80],
            "description": "\n\n".join([
                f.get("text", "") for f in feedback_list[:5] if f.get("text")
            ]),
            "expected_behavior": "",
            "actual_behavior": "",
            "affected_files": [],
            "priority": "medium",
            "labels": ["user-feedback"]
        }

    async def batch_synthesize_issues(
        self,
        clusters: List[Dict]
    ) -> List[Dict]:
        """
        Synthesize issues for multiple clusters
        
        Args:
            clusters: List of FeedbackCluster objects
            db: Database session
        
        Returns:
            List of synthesized issue dictionaries
        """
        synthesized = []
        
        from app.db.repositories import social_feedback_repo
        
        for cluster in clusters:
            # Get feedback for this cluster
            feedback_list = []
            for feedback_id in cluster.get("feedback_ids", []):
                feedback = social_feedback_repo.get_by_id(feedback_id)
                if feedback:
                    feedback_list.append(feedback)
            
            if not feedback_list:
                continue
            
            issue_data = await self.synthesize_issue(cluster, feedback_list)
            synthesized.append(issue_data)
        
        return synthesized

    async def synthesize_issue_from_feedback(
        self,
        main_feedback: Dict,
        related_feedback: List[Dict] = None
    ) -> tuple[str, str]:
        """
        Simple method to create issue title and body from feedback
        
        Args:
            main_feedback: Primary feedback to create issue from
            related_feedback: Optional related feedback for context
        
        Returns:
            Tuple of (title, body)
        """
        if not main_feedback.get("text"):
            title = "User Feedback"
            body = "No text provided"
            return title, body
        
        # Create title from feedback text (first 80 chars)
        title = main_feedback.get("text", "")[:80].strip()
        if len(main_feedback.get("text", "")) > 80:
            title = title.rsplit(" ", 1)[0] + "..."
        
        # Create body
        body = f"## Feedback\n\n{main_feedback.get('text', '')}\n\n"
        body += f"**Author:** @{main_feedback.get('author_username', 'unknown')}\n"
        body += f"**Likes:** {main_feedback.get('likes', 0)} | **Replies:** {main_feedback.get('replies', 0)} | **Reposts:** {main_feedback.get('reposts', 0)}\n"
        body += f"**Link:** https://twitter.com/{main_feedback.get('author_username', 'unknown')}/status/{main_feedback.get('reply_id', 'unknown')}\n\n"
        
        if related_feedback:
            body += "## Related Feedback\n\n"
            for feedback in related_feedback[:5]:
                if feedback.get("id") != main_feedback.get("id") and feedback.get("text"):
                    body += f"- {feedback.get('text', '')[:200]}... (by @{feedback.get('author_username', 'unknown')}, {feedback.get('likes', 0)} likes)\n\n"
        
        body += f"\n---\n*Generated by Echo from Twitter feedback*"
        
        return title, body
