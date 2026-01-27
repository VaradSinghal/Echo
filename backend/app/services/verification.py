"""
Automated Verification Service
Runs tests, build, and lint in Docker sandbox with retry logic
"""
import docker
import subprocess
import asyncio
from typing import Dict, List, Optional
from pathlib import Path
from app.core.config import settings
from app.models.repository_analysis import RepositoryAnalysis
from app.models.pull_request import PullRequest
from app.models.enums import PRStatus
import json


class VerificationService:
    def __init__(self):
        try:
            self.docker_client = docker.from_env()
            self.docker_available = True
        except Exception as e:
            print(f"⚠️ Docker not available: {e}. Verification will be skipped.")
            self.docker_client = None
            self.docker_available = False
            
        self.max_retries = settings.SANDBOX_MAX_RETRIES
        self.timeout = settings.SANDBOX_TIMEOUT_SECONDS

    async def verify_implementation(
        self,
        repo_path: Path,
        repo_analysis: RepositoryAnalysis,
        pr: PullRequest
    ) -> Dict:
        """
        Run full verification: tests, build, lint
        """
        results = {
            "tests_passed": False,
            "build_passed": False,
            "lint_passed": False,
            "type_check_passed": False,
            "error_message": None,
            "fix_suggestion": None,
            "test_output": "",
            "build_output": "",
            "lint_output": ""
        }
        
        if not self.docker_available:
            results["error_message"] = "Verification skipped: Docker not available"
            # Return "False" for passed but don't crash
            return results
        
        retry_count = 0
        
        while retry_count < self.max_retries:
            # Run tests
            test_result = await self._run_tests(repo_path, repo_analysis)
            results["tests_passed"] = test_result["passed"]
            results["test_output"] = test_result["output"]
            
            # Run build
            build_result = await self._run_build(repo_path, repo_analysis)
            results["build_passed"] = build_result["passed"]
            results["build_output"] = build_result["output"]
            
            # Run lint
            lint_result = await self._run_lint(repo_path, repo_analysis)
            results["lint_passed"] = lint_result["passed"]
            results["lint_output"] = lint_result["output"]
            
            # Run type check (if applicable)
            type_check_result = await self._run_type_check(repo_path, repo_analysis)
            results["type_check_passed"] = type_check_result["passed"]
            
            # Check if all passed
            if all([
                results["tests_passed"],
                results["build_passed"],
                results["lint_passed"],
                results["type_check_passed"]
            ]):
                break
            
            # If failed, generate fix suggestion
            if retry_count < self.max_retries - 1:
                fix_suggestion = await self._generate_fix_suggestion(results, repo_analysis)
                results["fix_suggestion"] = fix_suggestion
                
                # Apply fix (if possible)
                if fix_suggestion:
                    await self._apply_fix(repo_path, fix_suggestion, repo_analysis)
            
            retry_count += 1
        
        if retry_count >= self.max_retries:
            results["error_message"] = f"Verification failed after {self.max_retries} retries"
        
        return results

    async def _run_tests(self, repo_path: Path, repo_analysis: RepositoryAnalysis) -> Dict:
        """Run test suite"""
        test_framework = repo_analysis.test_framework
        build_system = repo_analysis.build_system
        
        commands = {
            "pytest": ["pytest", "-v"],
            "jest": ["npm", "test", "--", "--passWithNoTests"],
            "mocha": ["npm", "test"],
            "junit": ["mvn", "test"],
            "go": ["go", "test", "./..."],
            "cargo": ["cargo", "test"],
        }
        
        command = commands.get(test_framework)
        if not command:
            # Try generic test command
            if build_system == "npm":
                command = ["npm", "test"]
            elif build_system == "maven":
                command = ["mvn", "test"]
            else:
                return {"passed": True, "output": "No test framework detected"}
        
        try:
            result = await self._run_in_docker(repo_path, command, repo_analysis)
            return {
                "passed": result["exit_code"] == 0,
                "output": result["output"]
            }
        except Exception as e:
            return {
                "passed": False,
                "output": f"Error running tests: {str(e)}"
            }

    async def _run_build(self, repo_path: Path, repo_analysis: RepositoryAnalysis) -> Dict:
        """Run build command"""
        build_system = repo_analysis.build_system
        
        commands = {
            "npm": ["npm", "run", "build"],
            "yarn": ["yarn", "build"],
            "pnpm": ["pnpm", "build"],
            "maven": ["mvn", "clean", "compile"],
            "gradle": ["./gradlew", "build"],
            "cargo": ["cargo", "build"],
            "go": ["go", "build", "./..."],
        }
        
        command = commands.get(build_system)
        if not command:
            return {"passed": True, "output": "No build system detected"}
        
        try:
            result = await self._run_in_docker(repo_path, command, repo_analysis)
            return {
                "passed": result["exit_code"] == 0,
                "output": result["output"]
            }
        except Exception as e:
            return {
                "passed": False,
                "output": f"Error running build: {str(e)}"
            }

    async def _run_lint(self, repo_path: Path, repo_analysis: RepositoryAnalysis) -> Dict:
        """Run linter"""
        language = repo_analysis.primary_language
        
        commands = {
            "Python": ["ruff", "check", ".", "--fix"],
            "JavaScript": ["npm", "run", "lint"],
            "TypeScript": ["npm", "run", "lint"],
        }
        
        command = commands.get(language)
        if not command:
            # Try generic lint
            if repo_analysis.build_system == "npm":
                command = ["npm", "run", "lint"]
            else:
                return {"passed": True, "output": "No linter configured"}
        
        try:
            result = await self._run_in_docker(repo_path, command, repo_analysis)
            return {
                "passed": result["exit_code"] == 0,
                "output": result["output"]
            }
        except Exception as e:
            return {
                "passed": False,
                "output": f"Error running lint: {str(e)}"
            }

    async def _run_type_check(self, repo_path: Path, repo_analysis: RepositoryAnalysis) -> Dict:
        """Run type checker"""
        language = repo_analysis.primary_language
        
        if language == "TypeScript":
            command = ["npx", "tsc", "--noEmit"]
        elif language == "Python":
            command = ["mypy", "."]
        else:
            return {"passed": True, "output": "No type checker for this language"}
        
        try:
            result = await self._run_in_docker(repo_path, command, repo_analysis)
            return {
                "passed": result["exit_code"] == 0,
                "output": result["output"]
            }
        except Exception as e:
            return {
                "passed": False,
                "output": f"Error running type check: {str(e)}"
            }

    async def _run_in_docker(
        self,
        repo_path: Path,
        command: List[str],
        repo_analysis: RepositoryAnalysis
    ) -> Dict:
        """Run command in Docker container"""
        if not self.docker_available or not self.docker_client:
             return {
                "exit_code": 1,
                "output": "Docker not available. Verification skipped."
            }

        try:
            # Check if Docker is available
            self.docker_client.ping()
        except Exception as e:
            return {
                "exit_code": 1,
                "output": f"Docker not available: {str(e)}. Please ensure Docker Desktop is running."
            }
        
        # Determine base image
        base_image = self._get_docker_image(repo_analysis)
        
        # Create Dockerfile
        dockerfile_content = self._create_dockerfile(repo_analysis, base_image)
        dockerfile_path = repo_path / "Dockerfile.echo"
        try:
            dockerfile_path.write_text(dockerfile_content)
        except Exception as e:
             return {
                "exit_code": 1,
                "output": f"Failed to write Dockerfile: {e}"
            }
        
        # Build image
        image_tag = f"echo-{repo_analysis.repo_full_name.replace('/', '-').replace(':', '-')}"
        try:
            self.docker_client.images.build(
                path=str(repo_path),
                dockerfile=str(dockerfile_path),
                tag=image_tag,
                rm=True,
                timeout=self.timeout
            )
        except Exception as e:
            return {
                "exit_code": 1,
                "output": f"Failed to build Docker image: {str(e)}"
            }
        
        # Run container
        try:
            container = self.docker_client.containers.run(
                image_tag,
                command=command,
                detach=False,
                remove=True,
                stdout=True,
                stderr=True,
                timeout=self.timeout,
                mem_limit="2g"  # Limit memory usage
            )
            
            # Get output
            if isinstance(container, bytes):
                output = container.decode("utf-8")
            else:
                output = str(container)
            
            return {
                "exit_code": 0,
                "output": output
            }
        except docker.errors.ContainerError as e:
            output = ""
            if hasattr(e, 'stderr') and e.stderr:
                if isinstance(e.stderr, bytes):
                    output = e.stderr.decode("utf-8")
                else:
                    output = str(e.stderr)
            elif hasattr(e, 'stdout') and e.stdout:
                if isinstance(e.stdout, bytes):
                    output = e.stdout.decode("utf-8")
                else:
                    output = str(e.stdout)
            else:
                output = str(e)
            
            return {
                "exit_code": e.exit_status if hasattr(e, 'exit_status') else 1,
                "output": output
            }
        except Exception as e:
            return {
                "exit_code": 1,
                "output": f"Error running container: {str(e)}"
            }

    def _get_docker_image(self, repo_analysis: RepositoryAnalysis) -> str:
        """Get appropriate Docker base image"""
        language = repo_analysis.primary_language
        
        images = {
            "Python": "python:3.11-slim",
            "JavaScript": "node:20-slim",
            "TypeScript": "node:20-slim",
            "Java": "openjdk:17-slim",
            "Go": "golang:1.21",
            "Rust": "rust:1.75-slim",
        }
        
        return images.get(language, "ubuntu:22.04")

    def _create_dockerfile(self, repo_analysis: RepositoryAnalysis, base_image: str) -> str:
        """Create Dockerfile for sandbox execution"""
        dockerfile = f"FROM {base_image}\n\n"
        dockerfile += "WORKDIR /app\n"
        dockerfile += "COPY . .\n\n"
        
        # Install dependencies
        if repo_analysis.build_system == "npm":
            dockerfile += "RUN npm install\n"
        elif repo_analysis.build_system == "pip":
            dockerfile += "RUN pip install -r requirements.txt\n"
        elif repo_analysis.build_system == "maven":
            dockerfile += "RUN mvn dependency:resolve\n"
        
        return dockerfile

    async def _generate_fix_suggestion(
        self,
        results: Dict,
        repo_analysis: RepositoryAnalysis
    ) -> Optional[str]:
        """Generate fix suggestion using AI"""
        # This would use Grok to analyze errors and suggest fixes
        # Simplified for now
        if not results["tests_passed"]:
            return "Review test failures and fix implementation"
        if not results["build_passed"]:
            return "Fix build errors"
        if not results["lint_passed"]:
            return "Fix linting errors"
        return None

    async def _apply_fix(
        self,
        repo_path: Path,
        fix_suggestion: str,
        repo_analysis: RepositoryAnalysis
    ) -> bool:
        """Apply automated fix (placeholder)"""
        # Would use AI to generate and apply fixes
        return False
