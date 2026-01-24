"""
LinkedIn Ingestion Service
Web scraping approach for LinkedIn posts and comments
Uses Selenium for JavaScript-rendered content
"""
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from datetime import datetime
import re
import time
import json
from app.core.config import settings
from app.models.enums import FeedbackStatus, Platform
from app.db.repositories import social_feedback_repo


class LinkedInIngestionService:
    """
    LinkedIn scraping service for extracting post comments.
    
    Note: LinkedIn has strict anti-scraping measures. This service
    provides best-effort scraping for public posts. For reliable
    production use, consider LinkedIn's official API (requires approval).
    """
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        })
        self.is_authenticated = False
    
    def extract_post_id(self, url: str) -> Optional[str]:
        """
        Extract LinkedIn post ID from URL
        
        Supports formats:
        - https://www.linkedin.com/posts/username_activity-1234567890_
        - https://www.linkedin.com/feed/update/urn:li:activity:1234567890
        - https://www.linkedin.com/feed/update/urn:li:share:1234567890
        """
        patterns = [
            r'activity[:-](\d+)',
            r'share[:-](\d+)',
            r'ugcPost[:-](\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    def fetch_post_data_public(self, post_url: str) -> Optional[Dict]:
        """
        Fetch public LinkedIn post data without authentication.
        Limited information available for public posts.
        """
        try:
            response = self.session.get(post_url, timeout=10)
            if response.status_code != 200:
                print(f"⚠ LinkedIn returned status {response.status_code}")
                return None
            
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Extract basic post info from meta tags
            post_data = {
                "url": post_url,
                "id": self.extract_post_id(post_url),
            }
            
            # Try to get title/description from meta tags
            og_title = soup.find('meta', property='og:title')
            og_description = soup.find('meta', property='og:description')
            og_image = soup.find('meta', property='og:image')
            
            if og_title:
                post_data['title'] = og_title.get('content', '')
            if og_description:
                post_data['description'] = og_description.get('content', '')
            if og_image:
                post_data['image_url'] = og_image.get('content', '')
            
            # Try to extract author info
            author_elem = soup.find('a', {'data-tracking-control-name': 'public_post_feed-actor-name'})
            if author_elem:
                post_data['author'] = author_elem.get_text(strip=True)
            
            return post_data
            
        except Exception as e:
            print(f"✗ Failed to fetch LinkedIn post: {e}")
            return None
    
    def fetch_comments_with_selenium(
        self,
        post_url: str,
        limit: int = 50
    ) -> List[Dict]:
        """
        Fetch LinkedIn comments using Selenium for JavaScript rendering.
        Requires Chrome/Chromium and ChromeDriver.
        """
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
        except ImportError:
            print("⚠ Selenium not available for LinkedIn scraping")
            return []
        
        comments = []
        driver = None
        
        try:
            # Setup headless Chrome
            options = Options()
            options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            driver = webdriver.Chrome(options=options)
            driver.get(post_url)
            
            # Wait for page to load
            time.sleep(3)
            
            # Try to find comment elements
            # LinkedIn's structure changes frequently, so we try multiple selectors
            comment_selectors = [
                'article[data-urn*="comment"]',
                '.comments-comment-item',
                '.feed-shared-update-v2__comments-container article',
                '[data-test-id="comments-comment-item"]',
            ]
            
            for selector in comment_selectors:
                try:
                    comment_elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    if comment_elements:
                        for elem in comment_elements[:limit]:
                            try:
                                text_elem = elem.find_element(By.CSS_SELECTOR, '.comments-comment-item__main-content, .feed-shared-text')
                                author_elem = elem.find_element(By.CSS_SELECTOR, '.comments-comment-item__actor-link, .update-components-actor__name')
                                
                                comments.append({
                                    "id": elem.get_attribute('data-urn') or f"li_{len(comments)}",
                                    "text": text_elem.text if text_elem else "",
                                    "author": author_elem.text if author_elem else "Unknown",
                                    "likes": 0,  # Hard to reliably extract
                                    "created_at": datetime.utcnow(),
                                    "permalink": post_url,
                                })
                            except Exception:
                                continue
                        break
                except Exception:
                    continue
            
            print(f"✓ Fetched {len(comments)} LinkedIn comments")
            return comments
            
        except Exception as e:
            print(f"✗ LinkedIn Selenium scraping failed: {e}")
            return []
        finally:
            if driver:
                driver.quit()
    
    def fetch_comments_api_simulation(
        self,
        post_url: str,
        limit: int = 50
    ) -> List[Dict]:
        """
        Attempt to fetch comments by simulating LinkedIn's internal API.
        This is less reliable but doesn't require Selenium.
        """
        post_id = self.extract_post_id(post_url)
        if not post_id:
            return []
        
        # LinkedIn's Voyager API endpoints (may require auth)
        # This is a simplified approach that works for some public posts
        api_url = f"https://www.linkedin.com/voyager/api/feed/comments?q=comments&updateUrn=urn:li:activity:{post_id}"
        
        try:
            response = self.session.get(
                api_url,
                headers={
                    'Accept': 'application/vnd.linkedin.normalized+json+2.1',
                    'x-li-lang': 'en_US',
                    'x-restli-protocol-version': '2.0.0',
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                comments = []
                
                for element in data.get('included', []):
                    if 'commentText' in element or 'text' in element:
                        text = element.get('commentText', {}).get('text', '') or element.get('text', '')
                        if text:
                            comments.append({
                                "id": element.get('urn', f"li_{len(comments)}"),
                                "text": text,
                                "author": "LinkedIn User",  # Would need to resolve from included
                                "likes": element.get('likeCount', 0),
                                "created_at": datetime.utcnow(),
                                "permalink": post_url,
                            })
                
                return comments[:limit]
            
        except Exception as e:
            print(f"⚠ LinkedIn API simulation failed: {e}")
        
        return []
    
    def calculate_priority_score(self, comment: Dict) -> float:
        """Calculate priority score for LinkedIn comment"""
        likes = comment.get("likes", 0)
        
        return likes * settings.PRIORITIZATION_LIKE_WEIGHT
    
    def save_feedback(
        self,
        comment: Dict,
        post_id: str,
        repo_full_name: Optional[str] = None
    ) -> Dict:
        """Save LinkedIn comment as social feedback"""
        priority_score = self.calculate_priority_score(comment)
        
        feedback_data = {
            "platform": Platform.LINKEDIN.value,
            "post_id": post_id,
            "reply_id": comment.get("id"),
            "author_id": comment.get("author"),
            "author_username": comment.get("author"),
            "text": comment.get("text"),
            "likes": comment.get("likes", 0),
            "replies": 0,
            "reposts": 0,
            "views": 0,
            "priority_score": priority_score,
            "status": FeedbackStatus.PENDING.value,
            "raw_json": comment,
            "created_at": comment.get("created_at", datetime.utcnow()),
            "repo_full_name": repo_full_name,
            "source_url": comment.get("permalink"),
        }
        
        saved = social_feedback_repo.create(feedback_data)
        return saved
    
    def ingest_post_comments(
        self,
        post_url: str,
        repo_full_name: Optional[str] = None,
        limit: int = 50,
        use_selenium: bool = True
    ) -> List[Dict]:
        """
        Main ingestion: fetch and save LinkedIn comments
        
        Args:
            post_url: LinkedIn post URL
            repo_full_name: Repository to associate feedback with
            limit: Maximum comments to fetch
            use_selenium: Whether to use Selenium (more reliable but heavier)
        
        Returns:
            List of saved feedback dictionaries
        """
        post_id = self.extract_post_id(post_url)
        if not post_id:
            print(f"✗ Could not extract LinkedIn post ID from: {post_url}")
            return []
        
        # Try different methods
        comments = []
        
        if use_selenium:
            comments = self.fetch_comments_with_selenium(post_url, limit)
        
        if not comments:
            comments = self.fetch_comments_api_simulation(post_url, limit)
        
        if not comments:
            print("⚠ No LinkedIn comments found (scraping may be blocked)")
            # Return a placeholder that allows manual input
            return []
        
        saved_feedback = []
        for comment in comments:
            if not comment.get("text"):
                continue
            
            # Check for duplicates
            existing = social_feedback_repo.get_by_reply_id(
                Platform.LINKEDIN.value,
                comment.get("id")
            )
            if existing:
                continue
            
            saved = self.save_feedback(comment, post_id, repo_full_name)
            saved_feedback.append(saved)
        
        print(f"✓ Ingested {len(saved_feedback)} LinkedIn comments as feedback")
        return saved_feedback


# Singleton instance
linkedin_service = LinkedInIngestionService()
