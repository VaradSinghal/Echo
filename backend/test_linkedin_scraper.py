import asyncio
import sys
import os
import time
from unittest.mock import MagicMock

# Aggressive mocking
for module in [
    'google.generativeai', 'firebase_admin', 'firebase_admin.credentials',
    'firebase_admin.firestore', 'google.cloud.firestore', 'PIL', 'tweepy', 'praw',
    'openai', 'tiktoken', 'GitPython', 'pygit2', 'docker'
]:
    sys.modules[module] = MagicMock()

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.linkedin_ingestion import linkedin_service
from app.core.config import settings

async def test_scraper_debug(url: str):
    print(f"--- Verbose Test: LinkedIn Scraper ---", flush=True)
    
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager
    from selenium.webdriver.common.by import By

    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    print("Step 1: Initializing Driver...", flush=True)
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    try:
        print("Step 2: Authenticating...", flush=True)
        if linkedin_service.login(driver):
            print("✓ Login successful", flush=True)
            
            print(f"Step 3: Navigating to {url}...", flush=True)
            driver.get(url)
            time.sleep(15)
            
            print("Step 4: Calling fetch_comments_with_selenium directly...", flush=True)
            comments = linkedin_service.fetch_comments_with_selenium(url, limit=5, driver=driver)
            
            if comments:
                print(f"✓ Found {len(comments)} raw comments", flush=True)
                for i, c in enumerate(comments):
                    print(f"  [{i+1}] Author: {c.get('author')}, Likes: {c.get('likes')}, Text: {c.get('text')[:60]}...", flush=True)
            else:
                print("✗ No comments found by fetch_comments_with_selenium", flush=True)
                
                # Check what IS there
                print("\n--- Structural Audit ---")
                for s in ['section.comment', '.comment__text', 'article.comments-comment-item']:
                    found = driver.find_elements(By.CSS_SELECTOR, s)
                    print(f"Selector '{s}' found {len(found)} elements.")
        else:
            print("✗ Login failed", flush=True)
    except Exception as e:
        print(f"✗ Error: {e}", flush=True)
    finally:
        driver.quit()

if __name__ == "__main__":
    test_url = "https://www.linkedin.com/posts/samrat-bhardwaj_the-most-misleading-phase-of-dsa-preparation-share-7420104874555539456-qc0g?utm_source=share&utm_medium=member_desktop&rcm=ACoAAFJHN2kBTgONo3MJeqV1KLZuem_MjxW72dQ"
    
    if len(sys.argv) > 1:
        test_url = sys.argv[1]
        
    asyncio.run(test_scraper_debug(test_url))
