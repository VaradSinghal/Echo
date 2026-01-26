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
        import random
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0'
        ]
        self.session.headers.update({
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        })
        self.is_authenticated = False
        self.email = settings.LINKEDIN_EMAIL
        self.password = settings.LINKEDIN_PASSWORD

    def login(self, driver) -> bool:
        """Log in to LinkedIn using Selenium"""
        if self.is_authenticated:
            return True
        
        if not self.email or not self.password:
            print("⚠ LinkedIn credentials not configured. Skipping login.")
            return False
        
        try:
            print(f"Attempting login for {self.email}...")
            driver.get("https://www.linkedin.com/login")
            time.sleep(2)
            
            # Find and fill email
            email_elem = driver.find_element("id", "username")
            email_elem.send_keys(self.email)
            
            # Find and fill password
            password_elem = driver.find_element("id", "password")
            password_elem.send_keys(self.password)
            
            # Click login button
            password_elem.submit()
            time.sleep(5)
            
            # Check if login was successful (no longer on login page)
            if "login" not in driver.current_url.lower():
                self.is_authenticated = True
                print("✓ LinkedIn login successful")
                return True
            else:
                print("✗ LinkedIn login failed")
                return False
                
        except Exception as e:
            print(f"✗ Error during LinkedIn login: {e}")
            return False

    def _random_delay(self, min_sec=1, max_sec=3):
        """Add a randomized delay to mimic human behavior"""
        import random
        time.sleep(random.uniform(min_sec, max_sec))
    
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
            
            # 1. Try to get data from JSON-LD (most reliable for guest view)
            json_ld = soup.find('script', type='application/ld+json')
            if json_ld:
                try:
                    data = json.loads(json_ld.string)
                    # Handle both single object and list of objects
                    items = data if isinstance(data, list) else [data]
                    for item in items:
                        if item.get('@type') == 'SocialMediaPosting':
                            post_data['description'] = item.get('articleBody') or item.get('text')
                            if item.get('author'):
                                post_data['author'] = item['author'].get('name')
                        elif item.get('@type') == 'Person':
                            post_data['author'] = item.get('name')
                except Exception as e:
                    print(f"Warning: Failed to parse JSON-LD: {e}")

            # 2. Fallback: meta tags
            if not post_data.get('description'):
                og_description = soup.find('meta', property='og:description')
                if og_description:
                    post_data['description'] = og_description.get('content', '')
            
            if not post_data.get('author'):
                og_title = soup.find('meta', property='og:title')
                if og_title:
                    title_text = og_title.get('content', '')
                    # Often "Author on LinkedIn: description"
                    if ' on LinkedIn:' in title_text:
                        post_data['author'] = title_text.split(' on LinkedIn:')[0]

            og_image = soup.find('meta', property='og:image')
            if og_image:
                post_data['image_url'] = og_image.get('content', '')
            
            return post_data
            
        except Exception as e:
            print(f"✗ Failed to fetch LinkedIn post: {e}")
            return None
    
    def fetch_post_data_public_selenium(self, post_url: str) -> Optional[Dict]:
        """
        Fetch LinkedIn post data using Selenium.
        Extracts post text, author, and image URLs.
        """
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
        except ImportError:
            return None

        driver = None
        try:
            options = Options()
            options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            from selenium.webdriver.chrome.service import Service
            try:
                from webdriver_manager.chrome import ChromeDriverManager
                service = Service(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=options)
            except Exception as e:
                print(f"Warning: webdriver-manager failed: {e}. Falling back to default Chrome()")
                driver = webdriver.Chrome(options=options)
            
            driver.get(post_url)
            
            # Wait for main content
            time.sleep(3)
            
            post_data = {
                "url": post_url,
                "id": self.extract_post_id(post_url),
            }
            
            # Extract post text
            text_selectors = [
                '.feed-shared-update-v2__description',
                '.update-components-text',
                '.feed-shared-text-view',
                'span.break-words'
            ]
            for selector in text_selectors:
                try:
                    elem = driver.find_element(By.CSS_SELECTOR, selector)
                    if elem:
                        post_data['description'] = elem.text
                        break
                except:
                    continue
            
            # Extract author
            author_selectors = [
                '.update-components-actor__name',
                '.feed-shared-actor__title',
                'span[data-test-row-lockup-title]'
            ]
            for selector in author_selectors:
                try:
                    elem = driver.find_element(By.CSS_SELECTOR, selector)
                    if elem:
                        post_data['author'] = elem.text
                        break
                except:
                    continue
            
            # Extract images
            image_elements = driver.find_elements(By.CSS_SELECTOR, '.update-components-image__image, .feed-shared-image__container img')
            post_data['image_urls'] = [img.get_attribute('src') for img in image_elements if img.get_attribute('src')]
            
            return post_data
        except Exception as e:
            print(f"✗ Failed to fetch LinkedIn post data with Selenium: {e}")
            return None
        finally:
            if driver:
                driver.quit()

    def fetch_comments_with_selenium(
        self,
        post_url: str,
        limit: int = 50,
        driver=None
    ) -> List[Dict]:
        """
        Fetch LinkedIn comments using Selenium with improved selectors.
        Supports an optional pre-existing driver (for authenticated sessions).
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
        should_quit = False
        
        try:
            if driver is None:
                should_quit = True
                options = Options()
                options.add_argument('--headless')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
                
                from selenium.webdriver.chrome.service import Service
                try:
                    from webdriver_manager.chrome import ChromeDriverManager
                    service = Service(ChromeDriverManager().install())
                    driver = webdriver.Chrome(service=service, options=options)
                except Exception as e:
                    print(f"Warning: webdriver-manager failed: {e}. Falling back to default Chrome()")
                    driver = webdriver.Chrome(options=options)
            
            driver.get(post_url)
            
            # Wait for comments to load
            time.sleep(5)
            
            # Scroll down to load more comments if needed
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            # Try to click "Load more comments" if it exists
            try:
                load_more = driver.find_element(By.CSS_SELECTOR, 'button.comments-comments-list__load-more-comments-button')
                if load_more:
                    load_more.click()
                    time.sleep(2)
            except:
                pass

            # Improved comment selectors
            comment_items = driver.find_elements(By.CSS_SELECTOR, 'article.comments-comment-item, section.comment')
            
            for elem in comment_items[:limit]:
                try:
                    # Extract comment text
                    text = ""
                    text_selectors = [
                        '.comment__text',
                        '.comments-comment-item__main-content',
                        '.feed-shared-inline-show-more-text',
                        'p.attributed-text-segment-list__content'
                    ]
                    for selector in text_selectors:
                        try:
                            text_elem = elem.find_element(By.CSS_SELECTOR, selector)
                            # Use textContent for more robust extraction
                            text = driver.execute_script("return arguments[0].textContent;", text_elem)
                            if text:
                                text = text.strip()
                                break
                        except:
                            continue

                    if not text:
                        continue

                    # Extract author
                    author = "LinkedIn User"
                    author_selectors = [
                        '.comment__author',
                        '.comments-post-meta__name-text',
                        '.comments-comment-item__actor-link'
                    ]
                    for selector in author_selectors:
                        try:
                            author_elem = elem.find_element(By.CSS_SELECTOR, selector)
                            if author_elem and author_elem.text:
                                author = author_elem.text.strip()
                                break
                        except:
                            continue

                    # Extract likes
                    likes = 1 # Default to 1 for testing as requested
                    likes_selectors = [
                        '.comment__reactions-count',
                        '.comments-comment-social-bar__reactions-count'
                    ]
                    for selector in likes_selectors:
                        try:
                            likes_elem = elem.find_element(By.CSS_SELECTOR, selector)
                            # Use textContent via JS for robust extraction of hidden elements
                            likes_text = driver.execute_script("return arguments[0].textContent;", likes_elem)
                            if likes_text:
                                filtered_likes = re.sub(r'\D', '', likes_text)
                                if filtered_likes:
                                    extracted_likes = int(filtered_likes)
                                    if extracted_likes > likes:
                                        likes = extracted_likes
                                    break
                        except:
                            continue

                    comments.append({
                        "id": elem.get_attribute('data-urn') or f"li_{len(comments)}",
                        "text": text,
                        "author": author,
                        "likes": likes,
                        "created_at": datetime.utcnow(),
                        "permalink": post_url,
                    })
                except Exception as e:
                    print(f"Warning: Failed to parse individual comment: {e}")
                    continue
            
            print(f"✓ Fetched {len(comments)} LinkedIn comments")
            return comments
            
        except Exception as e:
            print(f"✗ LinkedIn Selenium scraping failed: {e}")
            return []
        finally:
            if driver and should_quit:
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
        
        feedback_id = social_feedback_repo.create(feedback_data)
        feedback_data["id"] = feedback_id
        return feedback_data
    
    async def ingest_post_comments(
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
        
        # Try to log in if credentials exist
        if use_selenium:
            driver = None
            try:
                from selenium import webdriver
                from selenium.webdriver.chrome.options import Options
                from selenium.webdriver.chrome.service import Service
                from webdriver_manager.chrome import ChromeDriverManager
                
                options = Options()
                options.add_argument('--headless')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
                
                service = Service(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=options)
                
                # Perform login
                self.login(driver)
                
                # Fetch comments with the logged-in driver
                # Note: fetch_comments_with_selenium normally creates its own driver,
                # so we might need a version that accepts an existing driver or
                # refactor fetch_comments_with_selenium.
                # For now, I'll update fetch_comments_with_selenium to take an optional driver.
                comments = self.fetch_comments_with_selenium(post_url, limit, driver=driver)
            except Exception as e:
                print(f"✗ Selenium ingestion failed: {e}")
                comments = []
            finally:
                if driver:
                    driver.quit()
        else:
            comments = self.fetch_comments_api_simulation(post_url, limit)
        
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
