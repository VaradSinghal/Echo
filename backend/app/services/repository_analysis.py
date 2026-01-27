"""
Repository Analysis Service
Detects language, framework, build system, and test framework
"""
import os
import yaml
import json
from typing import Dict, List, Optional
from pathlib import Path
from git import Repo
from app.db.repositories import repository_analysis_repo
from app.models.repository_analysis import RepositoryAnalysis
from app.core.config import settings
import httpx


class RepositoryAnalysisService:
    def __init__(self):
        self.sandbox_base = settings.SANDBOX_BASE_PATH

    async def analyze_repository(
        self,
        repo_full_name: str,
        repo_url: str,
        github_token: str
    ) -> Dict:
        """
        Analyze a repository and detect its stack
        
        Args:
            repo_full_name: owner/repo format
            repo_url: Repository URL
            github_token: GitHub access token
        
        Returns:
            Repository analysis dictionary
        """
        # Check if analysis already exists
        existing = repository_analysis_repo.get_by_repo(repo_full_name)
        
        if existing:
            return existing
        
        # Clone repository to sandbox
        repo_path = await self._clone_repository(repo_url, repo_full_name, github_token)
        
        if not repo_path:
            raise Exception("Failed to clone repository")
        
        try:
            # Detect stack
            analysis_obj = await self._detect_stack(repo_path, repo_full_name, repo_url)
            analysis_dict = vars(analysis_obj)
            analysis_dict["repo_full_name"] = repo_full_name
            analysis_dict["repo_url"] = repo_url
            
            # Save to database
            analysis_id = repository_analysis_repo.create_analysis(analysis_dict)
            analysis_dict["id"] = analysis_id
            
            return analysis_dict
        
        finally:
            # Cleanup: remove cloned repo (or keep for caching)
            # For now, we'll keep it for potential code generation
            pass

    async def _clone_repository(
        self,
        repo_url: str,
        repo_full_name: str,
        github_token: str
    ) -> Optional[Path]:
        """Clone repository to sandbox"""
        repo_path = Path(self.sandbox_base) / repo_full_name.replace("/", "_")
        
        if repo_path.exists():
            # Already cloned, return existing
            return repo_path
        
        # Clone with authentication
        auth_url = repo_url.replace("https://", f"https://{github_token}@")
        
        try:
            repo_path.mkdir(parents=True, exist_ok=True)
            Repo.clone_from(auth_url, str(repo_path))
            return repo_path
        except Exception as e:
            print(f"Error cloning repository: {e}")
            return None

    async def _detect_stack(
        self,
        repo_path: Path,
        repo_full_name: str,
        repo_url: str
    ) -> RepositoryAnalysis:
        """Detect technology stack from repository"""
        analysis = RepositoryAnalysis(
            repo_full_name=repo_full_name,
            repo_url=repo_url
        )
        
        # Detect primary language
        languages = await self._detect_languages(repo_path)
        analysis.languages = languages
        analysis.primary_language = languages[0] if languages else None
        
        # Detect framework
        analysis.framework = await self._detect_framework(repo_path, analysis.primary_language)
        
        # Detect build system
        analysis.build_system = await self._detect_build_system(repo_path, analysis.primary_language)
        
        # Detect test framework
        analysis.test_framework = await self._detect_test_framework(repo_path, analysis.primary_language)
        
        # Detect package manager
        analysis.package_manager = await self._detect_package_manager(repo_path, analysis.primary_language)
        
        # Get config files
        analysis.config_files = await self._find_config_files(repo_path)
        
        # Get source and test directories
        analysis.source_directories = await self._find_source_directories(repo_path, analysis.primary_language)
        analysis.test_directories = await self._find_test_directories(repo_path, analysis.primary_language)
        
        # Get dependencies
        dependencies = await self._extract_dependencies(repo_path, analysis.primary_language, analysis.build_system)
        analysis.dependencies = dependencies.get("dependencies", {})
        analysis.dev_dependencies = dependencies.get("dev_dependencies", {})
        
        # Get default branch
        repo = Repo(str(repo_path))
        analysis.default_branch = repo.active_branch.name if repo.active_branch else "main"
        
        return analysis

    async def _detect_languages(self, repo_path: Path) -> List[str]:
        """Detect programming languages used"""
        # Simple detection based on file extensions
        extensions = {}
        
        for file_path in repo_path.rglob("*"):
            if file_path.is_file():
                ext = file_path.suffix
                if ext:
                    extensions[ext] = extensions.get(ext, 0) + 1
        
        # Map extensions to languages
        lang_map = {
            ".py": "Python",
            ".js": "JavaScript",
            ".ts": "TypeScript",
            ".jsx": "JavaScript",
            ".tsx": "TypeScript",
            ".java": "Java",
            ".go": "Go",
            ".rs": "Rust",
            ".cpp": "C++",
            ".c": "C",
            ".rb": "Ruby",
            ".php": "PHP",
            ".swift": "Swift",
            ".kt": "Kotlin",
            ".scala": "Scala",
        }
        
        languages = []
        for ext, count in sorted(extensions.items(), key=lambda x: x[1], reverse=True):
            if ext in lang_map:
                lang = lang_map[ext]
                if lang not in languages:
                    languages.append(lang)
        
        return languages[:5]  # Top 5 languages

    async def _detect_framework(self, repo_path: Path, language: Optional[str]) -> Optional[str]:
        """Detect framework based on config files and structure"""
        if not language:
            return None
        
        # Check for framework-specific files
        framework_indicators = {
            "Python": {
                "django": ["manage.py", "settings.py"],
                "flask": ["app.py", "application.py"],
                "fastapi": ["main.py", "app/main.py"],
                "spring": ["pom.xml", "build.gradle"],
            },
            "JavaScript": {
                "react": ["package.json"],  # Check for react in dependencies
                "vue": ["vue.config.js", "vite.config.js"],
                "angular": ["angular.json"],
                "next": ["next.config.js"],
                "express": ["package.json"],  # Check for express
            },
            "TypeScript": {
                "react": ["package.json"],
                "next": ["next.config.js"],
                "angular": ["angular.json"],
            },
        }
        
        if language not in framework_indicators:
            return None
        
        for framework, indicators in framework_indicators[language].items():
            for indicator in indicators:
                if (repo_path / indicator).exists():
                    # Additional check for package.json frameworks
                    if indicator == "package.json":
                        pkg_json = repo_path / "package.json"
                        if pkg_json.exists():
                            with open(pkg_json) as f:
                                pkg = json.load(f)
                                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                                if framework in deps:
                                    return framework
                    else:
                        return framework
        
        return None

    async def _detect_build_system(self, repo_path: Path, language: Optional[str]) -> Optional[str]:
        """Detect build system"""
        build_systems = {
            "package.json": "npm",
            "yarn.lock": "yarn",
            "pnpm-lock.yaml": "pnpm",
            "pom.xml": "maven",
            "build.gradle": "gradle",
            "Cargo.toml": "cargo",
            "go.mod": "go",
            "requirements.txt": "pip",
            "Pipfile": "pipenv",
            "poetry.lock": "poetry",
            "Gemfile": "bundler",
            "composer.json": "composer",
        }
        
        for file_name, build_system in build_systems.items():
            if (repo_path / file_name).exists():
                return build_system
        
        return None

    async def _detect_test_framework(self, repo_path: Path, language: Optional[str]) -> Optional[str]:
        """Detect test framework"""
        if not language:
            return None
        
        test_frameworks = {
            "Python": ["pytest", "unittest", "nose"],
            "JavaScript": ["jest", "mocha", "vitest", "jasmine"],
            "TypeScript": ["jest", "mocha", "vitest"],
            "Java": ["junit", "testng"],
            "Go": ["testing"],
            "Rust": ["cargo test"],
        }
        
        if language not in test_frameworks:
            return None
        
        # Check package.json or requirements.txt
        if (repo_path / "package.json").exists():
            with open(repo_path / "package.json") as f:
                pkg = json.load(f)
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                for framework in test_frameworks[language]:
                    if framework in deps:
                        return framework
        
        if (repo_path / "requirements.txt").exists() or (repo_path / "pyproject.toml").exists():
            for framework in test_frameworks[language]:
                if framework in ["pytest", "unittest"]:
                    return framework
        
        return test_frameworks[language][0] if test_frameworks[language] else None

    async def _detect_package_manager(self, repo_path: Path, language: Optional[str]) -> Optional[str]:
        """Detect package manager"""
        if (repo_path / "package.json").exists():
            if (repo_path / "yarn.lock").exists():
                return "yarn"
            elif (repo_path / "pnpm-lock.yaml").exists():
                return "pnpm"
            else:
                return "npm"
        elif (repo_path / "requirements.txt").exists():
            return "pip"
        elif (repo_path / "Pipfile").exists():
            return "pipenv"
        elif (repo_path / "poetry.lock").exists():
            return "poetry"
        elif (repo_path / "go.mod").exists():
            return "go"
        elif (repo_path / "Cargo.toml").exists():
            return "cargo"
        
        return None

    async def _find_config_files(self, repo_path: Path) -> Dict[str, str]:
        """Find configuration files"""
        config_files = {}
        
        config_patterns = {
            "package.json": "package.json",
            "tsconfig.json": "tsconfig.json",
            "webpack.config.js": "webpack.config.js",
            "vite.config.js": "vite.config.js",
            "next.config.js": "next.config.js",
            "pom.xml": "pom.xml",
            "build.gradle": "build.gradle",
            "Cargo.toml": "Cargo.toml",
            "go.mod": "go.mod",
            "requirements.txt": "requirements.txt",
            "pyproject.toml": "pyproject.toml",
            ".env.example": ".env.example",
        }
        
        for pattern, key in config_patterns.items():
            file_path = repo_path / pattern
            if file_path.exists():
                config_files[key] = str(file_path.relative_to(repo_path))
        
        return config_files

    async def _find_source_directories(self, repo_path: Path, language: Optional[str]) -> List[str]:
        """Find source code directories"""
        common_dirs = ["src", "lib", "app", "source", "packages"]
        found_dirs = []
        
        for dir_name in common_dirs:
            dir_path = repo_path / dir_name
            if dir_path.is_dir():
                found_dirs.append(dir_name)
        
        return found_dirs

    async def _find_test_directories(self, repo_path: Path, language: Optional[str]) -> List[str]:
        """Find test directories"""
        common_dirs = ["tests", "test", "__tests__", "spec", "specs"]
        found_dirs = []
        
        for dir_name in common_dirs:
            dir_path = repo_path / dir_name
            if dir_path.is_dir():
                found_dirs.append(dir_name)
        
        return found_dirs

    async def _extract_dependencies(
        self,
        repo_path: Path,
        language: Optional[str],
        build_system: Optional[str]
    ) -> Dict[str, Dict]:
        """Extract dependencies from package files"""
        dependencies = {}
        dev_dependencies = {}
        
        if build_system == "npm" or build_system == "yarn" or build_system == "pnpm":
            pkg_json = repo_path / "package.json"
            if pkg_json.exists():
                with open(pkg_json) as f:
                    pkg = json.load(f)
                    dependencies = pkg.get("dependencies", {})
                    dev_dependencies = pkg.get("devDependencies", {})
        
        elif build_system == "maven":
            pom_xml = repo_path / "pom.xml"
            if pom_xml.exists():
                # Would need XML parsing - simplified for now
                dependencies = {"maven": "detected"}
        
        elif build_system == "pip" or build_system == "pipenv":
            req_txt = repo_path / "requirements.txt"
            if req_txt.exists():
                with open(req_txt) as f:
                    deps = {}
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            # Parse package==version
                            if "==" in line:
                                pkg, version = line.split("==", 1)
                                deps[pkg.strip()] = version.strip()
                            else:
                                deps[line] = "*"
                    dependencies = deps
        
        return {
            "dependencies": dependencies,
            "dev_dependencies": dev_dependencies
        }
