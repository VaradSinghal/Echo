"""
Test-First Code Generation Service
Generates failing tests first, then implementation code using Google Gemini
"""
from typing import Dict, List, Optional
from pathlib import Path
import google.generativeai as genai
from app.core.config import settings
from app.models.enums import PRStatus
import json


class CodeGenerationService:
    def __init__(self):
        if settings.ACTIVE_GEMINI_KEY:
            genai.configure(api_key=settings.ACTIVE_GEMINI_KEY)
            self.model_name = settings.SYNTHESIS_MODEL # Using the same powerful model for coding
        else:
            print("[WARN] GEMINI_API_KEY not found. Code generation will be disabled.")
            self.model_name = None
        self.sandbox_base = settings.SANDBOX_BASE_PATH

    async def generate_test_first_implementation(
        self,
        cluster: Dict,
        repo_analysis: Dict,
        issue_description: str
    ) -> Dict:
        """
        Generate test-first code implementation
        """
        repo_path = Path(self.sandbox_base) / repo_analysis.get("repo_full_name", "").replace("/", "_")
        
        if not repo_path.exists():
            raise Exception("Repository not found in sandbox")
        
        # Build context for code generation
        context = self._build_code_context(cluster, repo_analysis, repo_path)
        
        # Step 0: Generate Implementation Plan
        implementation_plan = await self._generate_plan(context)
        context["implementation_plan"] = implementation_plan

        # Step 1: Generate failing tests
        test_files = await self._generate_failing_tests(context, repo_path)
        
        # Step 2: Verify tests fail (VerificationService logic called separately or integrated later)
        # For this service, we just generate. The orchestration layer handles running verification.
        test_results = {"passed": False, "output": "Tests generated but not run yet"}
        
        # Step 3: Generate implementation code
        implementation_files = await self._generate_implementation(
            context,
            test_files,
            repo_path
        )
        
        return {
            "test_files": test_files,
            "implementation_files": implementation_files,
            "implementation_plan": implementation_plan,
            "test_results": test_results
        }

    def _build_code_context(
        self,
        cluster: Dict,
        repo_analysis: Dict,
        repo_path: Path
    ) -> Dict:
        """Build context for code generation"""
        # Read relevant source files
        relevant_files = []
        if cluster.get("probable_affected_files"):
            for file_path in cluster.get("probable_affected_files", [])[:5]:
                full_path = repo_path / file_path
                if full_path.exists():
                    try:
                        with open(full_path, "r", encoding="utf-8") as f:
                            relevant_files.append({
                                "path": file_path,
                                "content": f.read()[:2000]  # Limit size
                            })
                    except Exception:
                        pass
        
        return {
            "issue_title": cluster.get("issue_title", ""),
            "issue_description": cluster.get("issue_description", ""),
            "expected_behavior": cluster.get("expected_behavior", ""),
            "actual_behavior": cluster.get("actual_behavior", ""),
            "language": repo_analysis.get("primary_language"),
            "framework": repo_analysis.get("framework"),
            "test_framework": repo_analysis.get("test_framework"),
            "build_system": repo_analysis.get("build_system"),
            "source_dirs": repo_analysis.get("source_directories", []),
            "test_dirs": repo_analysis.get("test_directories", []),
            "relevant_files": relevant_files,
            "dependencies": repo_analysis.get("dependencies", {})
        }

    async def _generate_plan(self, context: Dict) -> str:
        """Generate a natural language implementation plan"""
        prompt = f"""Create a detailed implementation plan for the following issue:
        
Title: {context['issue_title']}
Description: {context['issue_description']}
Expected: {context['expected_behavior']}
Actual: {context['actual_behavior']}

Start by analyzing the issue, then list the specific files you will create or modify.
Explain the strategy for testing first.
"""
        try:
            model = genai.GenerativeModel(self.model_name)
            response = await model.generate_content_async(prompt)
            return response.text
        except Exception as e:
            print(f"Error generating plan: {e}")
            return "Failed to generate implementation plan."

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
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=5000,
                )
            )
            
            result_text = response.text
            print(f"DEBUG: Raw Gemini Test Response: {result_text}")
            test_data = self._parse_code_response(result_text)
            
            # Write test files
            test_files = []
            for file_data in test_data.get("files", []):
                file_path = repo_path / file_data["path"]
                file_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(file_data["content"])
                
                test_files.append({
                    "path": file_data["path"],
                    "content": file_data["content"]
                })
            
            return test_files
        
        except Exception as e:
            print(f"Error generating tests with Gemini: {e}")
            return []

    async def _regenerate_tests(
        self,
        context: Dict,
        repo_path: Path,
        test_results: Dict
    ) -> List[Dict]:
        """Regenerate tests if they're passing when they shouldn't"""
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

Plan: {context.get('implementation_plan', '')}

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
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=6000,
                )
            )
            
            result_text = response.text
            print(f"DEBUG: Raw Gemini Response: {result_text}")
            impl_data = self._parse_code_response(result_text)
            
            # Write implementation files
            impl_files = []
            for file_data in impl_data.get("files", []):
                file_path = repo_path / file_data["path"]
                file_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(file_data["content"])
                
                impl_files.append({
                    "path": file_data["path"],
                    "content": file_data["content"]
                })
            
            return impl_files
        
        except Exception as e:
            print(f"Error generating implementation with Gemini: {e}")
            return []

    async def _run_tests(self, repo_path: Path, repo_analysis: Dict) -> Dict:
        """Run tests and return results"""
        # This will be implemented in verification service
        # Placeholder for now
        return {
            "passed": False,
            "output": "Tests not run yet"
        }

    def _parse_code_response(self, response_text: str) -> Dict:
        """Parse AI code generation response"""
        import re
        try:
            # Try to find JSON block with regex first (most robust)
            # Match ```json { ... } ``` or ``` { ... } ```
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(1)
            else:
                # Fallback: strictly find first { and last }
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                
                if json_start != -1 and json_end != -1:
                    json_text = response_text[json_start:json_end]
                else:
                    # If regex failed and braces not found, check if it's just raw JSON without blocks
                    # Sometimes models just return the JSON
                    if response_text.strip().startswith("{") and response_text.strip().endswith("}"):
                        json_text = response_text.strip()
                    else:
                        print("No JSON found in response")
                        return {"files": []}
            
            # Clean up potential markdown artifacts inside the block if any
            json_text = json_text.strip()
            
            return json.loads(json_text)
        except Exception as e:
            print(f"Error parsing code response: {e}")
            # print(f"Failed JSON text preview: {json_text[:200]}...")
            return {"files": []}
