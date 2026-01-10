# This model is deprecated - use app.db.repositories.repository_analysis_repo instead
from datetime import datetime
import uuid


class RepositoryAnalysis:
    """Deprecated - Use Firestore repositories instead"""
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self.repo_full_name = kwargs.get('repo_full_name', '')
        self.repo_url = kwargs.get('repo_url')
        self.default_branch = kwargs.get('default_branch', 'main')
        self.primary_language = kwargs.get('primary_language')
        self.languages = kwargs.get('languages', [])
        self.framework = kwargs.get('framework')
        self.build_system = kwargs.get('build_system')
        self.test_framework = kwargs.get('test_framework')
        self.package_manager = kwargs.get('package_manager')
        self.config_files = kwargs.get('config_files', {})
        self.source_directories = kwargs.get('source_directories', [])
        self.test_directories = kwargs.get('test_directories', [])
        self.dependencies = kwargs.get('dependencies', {})
        self.dev_dependencies = kwargs.get('dev_dependencies', {})
        self.analyzed_at = kwargs.get('analyzed_at', datetime.utcnow())
        self.analysis_version = kwargs.get('analysis_version', '1.0')


