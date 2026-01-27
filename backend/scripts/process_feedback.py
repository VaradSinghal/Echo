
import asyncio
import os
import sys
from pathlib import Path

# Set up PYTHONPATH to include the backend directory
sys.path.append(os.path.join(os.getcwd(), "backend"))

from app.db.database import init_firebase
from app.core.config import settings
from app.services.orchestration import OrchestrationService

async def process_top_feedback():
    print("🚀 Starting Echo Pipeline via OrchestrationService...")
    init_firebase()
    
    # Configuration
    repo_full_name = "VaradSinghal/Echo"
    # Note: In a real scenario, use env vars. Keeping hardcoded for this demo script as per previous state.
    github_token = os.getenv("GITHUB_TOKEN")
    
    # Setup Sandbox
    base_sandbox = os.path.abspath("echo-sandbox")
    os.makedirs(base_sandbox, exist_ok=True)
    settings.SANDBOX_BASE_PATH = base_sandbox
    print(f"📂 Sandbox configured at: {base_sandbox}")

    orchestrator = OrchestrationService()
    
    try:
        print("▶️  Triggering pipeline: process_top_feedback_to_pr")
        result = await orchestrator.process_top_feedback_to_pr(
            repo_full_name=repo_full_name,
            github_token=github_token,
            min_likes=1,
            max_feedback=5 # Process top feedback cluster
        )
        
        print("\n🏁 Pipeline Execution Result:")
        import json
        print(json.dumps(result, indent=2))
        
        if result.get("status") == "pr_created":
            print(f"\n✅ SUCCESS: PR Created at {result.get('pr_url')}")
            print(f"   Verification: {result.get('verification')}")
        else:
            print(f"\nℹ️  Status: {result.get('status')} - {result.get('message')}")

    except Exception as e:
        print(f"\n❌ Pipeline Failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(process_top_feedback())
