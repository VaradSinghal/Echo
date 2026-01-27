
import asyncio
from app.db.repositories import social_feedback_repo
from app.db.database import init_firebase

async def check_feedback():
    init_firebase()
    feedback = social_feedback_repo.get_all()
    print(f"Total feedback found: {len(feedback)}")
    if feedback:
        # Sort by likes descending
        feedback.sort(key=lambda x: x.get('likes', 0), reverse=True)
        top = feedback[0]
        print(f"Top feedback: {top.get('text')}")
        print(f"Likes: {top.get('likes')}")
        print(f"Platform: {top.get('platform')}")
        print(f"Repo: {top.get('repo_full_name')}")

if __name__ == "__main__":
    asyncio.run(check_feedback())
