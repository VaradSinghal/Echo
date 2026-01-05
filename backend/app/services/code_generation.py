"""
Test-First Code Generation Service
Generates failing tests first, then implementation code using Grok-Code-Fast-1
"""
from typing import Dict, List, Optional
from pathlib import Path
from openai import OpenAI
from app.core.config import settings
from app.models.feedback_cluster import FeedbackCluster
from app.models.repository_analysis import RepositoryAnalysis
from app.models.pull_request import PullRequest
from app.models.enums import PRStatus
from sqlalchemy.orm import Session
import json


class CodeGenerationService:
    def __init__(self):
        self.client = OpenAI(
            api_key=settings.GROK_API_KEY,
            base_url=settings.GROK_BASE_URL
        )
        self.model = "grok-code-fast-1"  # Adjust based on actual model name
        self.sandbox_base = settings.SANDBOX_BASE_PATH

    async def generate_test_first_implementation(
        self,
        cluster: FeedbackCluster,
        repo_analysis: RepositoryAnalysis,
        issue_description: str,
        db: Session
    ) -> Dict:
        """
        Generate test-first code implementation
        
        Args:
            cluster: FeedbackCluster with issue data
            repo_analysis: RepositoryAnalysis with stack info
            issue_description: GitHub issue description
            db: Database session
        
        Returns:
            Dictionary with test files and implementation files
        """
        repo_path = Path(self.sandbox_base) / repo_analysis.repo_full_name.replace("/", "_")
        
        if not repo_path.exists():
            raise Exception("Repository not found in sandbox")
        
        # Build context for code generation
        context = self._build_code_context(cluster, repo_analysis, repo_path)
        
        # Step 1: Generate failing tests
        test_files = await self._generate_failing_tests(context, repo_path)
        
        # Step 2: Verify tests fail
        test_results = await self._run_tests(repo_path, repo_analysis)
        
        if test_results.get("passed"):
            # Tests shouldn't pass yet - regenerate
            test_files = await self._regenerate_tests(context, repo_path, test_results)
        
        # Step 3: Generate implementation code
        implementation_files = await self._generate_implementation(
            context,
            test_files,
            repo_path
        )
        
        # Step 4: Create implementation plan
        implementation_plan = self._create_implementation_plan(
            test_files,
            implementation_files,
            cluster
        )
        
        return {
            "test_files": test_files,
            "implementation_files": implementation_files,
            "implementation_plan": implementation_plan,
            "test_results": test_results
        }

    def _build_code_context(
        self,
        cluster: FeedbackCluster,
        repo_analysis: RepositoryAnalysis,
        repo_path: Path
    ) -> Dict:
        """Build context for code generation"""
        # Read relevant source files
        relevant_files = []
        if cluster.probable_affected_files:
            for file_path in cluster.probable_affected_files[:5]:
                full_path = repo_path / file_path
                if full_path.exists():
                    try:
                        with open(full_path) as f:
                            relevant_files.append({
                                "path": file_path,
                                "content": f.read()[:2000]  # Limit size
                            })
                    except Exception:
                        pass
        
        return {
            "issue_title": cluster.issue_title,
            "issue_description": cluster.issue_description,
            "expected_behavior": cluster.expected_behavior,
            "actual_behavior": cluster.actual_behavior,
            "language": repo_analysis.primary_language,
            "framework": repo_analysis.framework,
            "test_framework": repo_analysis.test_framework,
            "build_system": repo_analysis.build_system,
            "source_dirs": repo_analysis.source_directories,
            "test_dirs": repo_analysis.test_directories,
            "relevant_files": relevant_files,
            "dependencies": repo_analysis.dependencies
        }

    async def _generate_failing_tests(self, context: Dict, repo_path: Path) -> List[Dict]:
        """Generate failing tests that reproduce the issue"""
        prompt = f"""Generate failing tests for the following issue:

Title: {context['issue_title']}
Description: {context['issue_description']}
Expected: {context['expected_behavior']}
Actual: {context['actual_behavior']}

Language: {context['language']}
Test Framework: {context['test_framework']}
Source Directories: {context['source_dirs']}
Test Directories: {context['test_dirs']}

Relevant Files:
{json.dumps(context['relevant_files'], indent=2)}

Generate test files that:
1. Reproduce the issue (tests should fail)
2. Follow the project's testing patterns
3. Are placed in the correct test directory
4. Test the expected behavior

Return JSON format:
{{
  "files": [
    {{
      "path": "test/path/to/test_file.py",
      "content": "test code here"
    }}
  ]
}}
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at writing test-first code. Generate failing tests that clearly reproduce the issue."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            result_text = response.choices[0].message.content
            test_data = self._parse_code_response(result_text)
            
            # Write test files
            test_files = []
            for file_data in test_data.get("files", []):
                file_path = repo_path / file_data["path"]
                file_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(file_path, "w") as f:
                    f.write(file_data["content"])
                
                test_files.append({
                    "path": file_data["path"],
                    "content": file_data["content"]
                })
            
            return test_files
        
        except Exception as e:
            print(f"Error generating tests: {e}")
            return []

    async def _regenerate_tests(
        self,
        context: Dict,
        repo_path: Path,
        test_results: Dict
    ) -> List[Dict]:
        """Regenerate tests if they're passing when they shouldn't"""
        # Similar to _generate_failing_tests but with feedback
        return await self._generate_failing_tests(context, repo_path)

    async def _generate_implementation(
        self,
        context: Dict,
        test_files: List[Dict],
        repo_path: Path
    ) -> List[Dict]:
        """Generate implementation code to make tests pass"""
        prompt = f"""Generate implementation code to make these tests pass:

Issue: {context['issue_title']}
Description: {context['issue_description']}

Tests Generated:
{json.dumps(test_files, indent=2)}

Relevant Source Files:
{json.dumps(context['relevant_files'], indent=2)}

Language: {context['language']}
Framework: {context['framework']}

Generate implementation files that:
1. Make all tests pass
2. Follow the project's code style
3. Are placed in the correct source directories
4. Implement the expected behavior

Return JSON format:
{{
  "files": [
    {{
      "path": "src/path/to/implementation.py",
      "content": "implementation code here"
    }}
  ]
}}
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert developer. Generate clean, maintainable code that makes tests pass."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=3000
            )
            
            result_text = response.choices[0].message.content
            impl_data = self._parse_code_response(result_text)
            
            # Write implementation files
            impl_files = []
            for file_data in impl_data.get("files", []):
                file_path = repo_path / file_data["path"]
                file_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(file_path, "w") as f:
                    f.write(file_data["content"])
                
                impl_files.append({
                    "path": file_data["path"],
                    "content": file_data["content"]
                })
            
            return impl_files
        
        except Exception as e:
            print(f"Error generating implementation: {e}")
            return []

    async def _run_tests(self, repo_path: Path, repo_analysis: RepositoryAnalysis) -> Dict:
        """Run tests and return results"""
        # This will be implemented in verification service
        # Placeholder for now
        return {
            "passed": False,
            "output": "Tests not run yet"
        }

    def _parse_code_response(self, response_text: str) -> Dict:
        """Parse AI code generation response"""
        try:
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            else:
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                json_text = response_text[json_start:json_end]
            
            return json.loads(json_text)
        except Exception as e:
            print(f"Error parsing code response: {e}")
            return {"files": []}

    def _create_implementation_plan(
        self,
        test_files: List[Dict],
        impl_files: List[Dict],
        cluster: FeedbackCluster
    ) -> str:
        """Create human-readable implementation plan"""
        plan = f"## Implementation Plan\n\n"
        plan += f"**Issue:** {cluster.issue_title}\n\n"
        plan += f"### Test Files Created:\n"
        for test_file in test_files:
            plan += f"- `{test_file['path']}`\n"
        plan += f"\n### Implementation Files:\n"
        for impl_file in impl_files:
            plan += f"- `{impl_file['path']}`\n"
        plan += f"\n### Changes:\n"
        plan += f"- Implements: {cluster.expected_behavior}\n"
        plan += f"- Fixes: {cluster.actual_behavior}\n"
        
        return plan
