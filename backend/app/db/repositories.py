"""
Firestore Repository Classes
Replaces SQLAlchemy models with Firestore document operations
"""
from typing import Optional, List, Dict, Any
from datetime import datetime
from google.cloud.firestore import Client as FirestoreClient
from app.db.database import get_db
from app.models.enums import FeedbackStatus, ClusterStatus, IssueStatus, PRStatus


class BaseRepository:
    """Base repository with common Firestore operations"""
    
    def __init__(self, collection_name: str):
        self.collection_name = collection_name
    
    def _get_collection(self) -> Any:
        """Get Firestore collection reference"""
        db = get_db()
        return db.collection(self.collection_name)
    
    def _to_dict(self, doc_snapshot) -> Optional[Dict[str, Any]]:
        """Convert Firestore document to dictionary"""
        if not doc_snapshot.exists:
            return None
        data = doc_snapshot.to_dict()
        data['id'] = doc_snapshot.id
        return data
    
    def create(self, data: Dict[str, Any], doc_id: Optional[str] = None) -> str:
        """Create a new document"""
        collection = self._get_collection()
        if doc_id:
            collection.document(doc_id).set(data)
            return doc_id
        else:
            doc_ref = collection.add(data)
            return doc_ref[1].id
    
    def get_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get document by ID"""
        doc = self._get_collection().document(doc_id).get()
        return self._to_dict(doc)
    
    def update(self, doc_id: str, data: Dict[str, Any]) -> bool:
        """Update document"""
        self._get_collection().document(doc_id).update(data)
        return True
    
    def delete(self, doc_id: str) -> bool:
        """Delete document"""
        self._get_collection().document(doc_id).delete()
        return True
    
    def query(self, filters: List[tuple] = None, order_by: Optional[str] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Query documents
        
        Args:
            filters: List of (field, operator, value) tuples, e.g., [('status', '==', 'pending')]
            order_by: Field name to order by
            limit: Maximum number of results
        """
        query = self._get_collection()
        
        if filters:
            for field, operator, value in filters:
                if operator == '==':
                    query = query.where(field, '==', value)
                elif operator == '!=':
                    query = query.where(field, '!=', value)
                elif operator == '>':
                    query = query.where(field, '>', value)
                elif operator == '>=':
                    query = query.where(field, '>=', value)
                elif operator == '<':
                    query = query.where(field, '<', value)
                elif operator == '<=':
                    query = query.where(field, '<=', value)
                elif operator == 'in':
                    query = query.where(field, 'in', value)
                elif operator == 'array_contains':
                    query = query.where(field, 'array_contains', value)
        
        if order_by:
            query = query.order_by(order_by)
        
        if limit:
            query = query.limit(limit)
        
        docs = query.stream()
        return [self._to_dict(doc) for doc in docs if doc.exists]
    
    def get_all(self) -> List[Dict[str, Any]]:
        """Get all documents"""
        return self.query()


class SocialFeedbackRepository(BaseRepository):
    """Repository for SocialFeedback documents"""
    
    def __init__(self):
        super().__init__("social_feedback")
    
    def create_feedback(self, feedback_data: Dict[str, Any]) -> str:
        """Create a new social feedback document"""
        # Set defaults
        feedback_data.setdefault('created_at', datetime.utcnow())
        feedback_data.setdefault('status', FeedbackStatus.PENDING.value)
        feedback_data.setdefault('likes', 0)
        feedback_data.setdefault('replies', 0)
        feedback_data.setdefault('reposts', 0)
        feedback_data.setdefault('views', 0)
        feedback_data.setdefault('priority_score', 0.0)
        
        # Convert enums to strings
        if 'status' in feedback_data and isinstance(feedback_data['status'], FeedbackStatus):
            feedback_data['status'] = feedback_data['status'].value
        
        return self.create(feedback_data)
    
    def get_by_reply_id(self, platform_or_reply_id: str, reply_id: str = None) -> Optional[Dict[str, Any]]:
        """Get feedback by reply_id (unique per platform)"""
        # Support both old (reply_id only) and new (platform, reply_id) signatures
        if reply_id is None:
            # Old signature: just reply_id
            results = self.query([('reply_id', '==', platform_or_reply_id)])
        else:
            # New signature: platform, reply_id
            results = self.query([
                ('platform', '==', platform_or_reply_id),
                ('reply_id', '==', reply_id)
            ])
        return results[0] if results else None
    
    def get_by_platform(self, platform: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all feedback for a specific platform"""
        return self.query(
            filters=[('platform', '==', platform)],
            order_by='created_at',
            limit=limit
        )
    
    def get_by_cluster_id(self, cluster_id: str) -> List[Dict[str, Any]]:
        """Get all feedback in a cluster"""
        return self.query([('cluster_id', '==', cluster_id)])
    
    def get_by_status(self, status: FeedbackStatus) -> List[Dict[str, Any]]:
        """Get feedback by status"""
        return self.query([('status', '==', status.value)])
    
    def get_by_repo(self, repo_full_name: str) -> List[Dict[str, Any]]:
        """Get all feedback for a repository"""
        return self.query([('repo_full_name', '==', repo_full_name)])
    
    def update_embedding(self, feedback_id: str, embedding: List[float]) -> bool:
        """Update embedding vector (stored in Pinecone, reference stored here)"""
        # Note: Actual vector is stored in Pinecone, we just store a flag
        return self.update(feedback_id, {'has_embedding': True, 'embedding_stored_at': datetime.utcnow()})

    def get_top_liked(
        self,
        repo_full_name: Optional[str] = None,
        min_likes: int = 1,
        limit: int = 1
    ) -> List[Dict[str, Any]]:
        """Get top liked feedback, optionally scoped to a repo"""
        if repo_full_name:
            feedback_list = self.get_by_repo(repo_full_name)
        else:
            feedback_list = self.get_all()

        if min_likes is not None:
            feedback_list = [
                feedback for feedback in feedback_list
                if (feedback.get("likes") or 0) >= min_likes
            ]

        feedback_list.sort(key=lambda x: x.get("likes", 0), reverse=True)

        if limit:
            return feedback_list[:limit]
        return feedback_list


class FeedbackClusterRepository(BaseRepository):
    """Repository for FeedbackCluster documents"""
    
    def __init__(self):
        super().__init__("feedback_clusters")
    
    def create_cluster(self, cluster_data: Dict[str, Any]) -> str:
        """Create a new feedback cluster"""
        cluster_data.setdefault('created_at', datetime.utcnow())
        cluster_data.setdefault('status', ClusterStatus.PENDING.value)
        cluster_data.setdefault('average_priority_score', 0.0)
        cluster_data.setdefault('total_engagement', 0)
        cluster_data.setdefault('developer_approved', False)
        
        # Convert enums to strings
        if 'status' in cluster_data and isinstance(cluster_data['status'], ClusterStatus):
            cluster_data['status'] = cluster_data['status'].value
        
        return self.create(cluster_data)
    
    def get_by_status(self, status: ClusterStatus) -> List[Dict[str, Any]]:
        """Get clusters by status"""
        return self.query([('status', '==', status.value)])
    
    def get_by_github_issue_number(self, repo_full_name: str, issue_number: int) -> Optional[Dict[str, Any]]:
        """Get cluster by GitHub issue number"""
        results = self.query([
            ('github_repo_full_name', '==', repo_full_name),
            ('github_issue_number', '==', issue_number)
        ])
        return results[0] if results else None
    
    def get_by_repo(self, repo_full_name: str) -> List[Dict[str, Any]]:
        """Get all clusters for a repository"""
        return self.query([('github_repo_full_name', '==', repo_full_name)])


class GitHubIssueRepository(BaseRepository):
    """Repository for GitHubIssue documents"""
    
    def __init__(self):
        super().__init__("github_issues")
    
    def create_issue(self, issue_data: Dict[str, Any]) -> str:
        """Create a new GitHub issue"""
        issue_data.setdefault('created_at', datetime.utcnow())
        issue_data.setdefault('status', IssueStatus.DRAFT.value)
        issue_data.setdefault('developer_approved', False)
        
        # Convert enums to strings
        if 'status' in issue_data and isinstance(issue_data['status'], IssueStatus):
            issue_data['status'] = issue_data['status'].value
        
        return self.create(issue_data)
    
    def get_by_cluster_id(self, cluster_id: str) -> Optional[Dict[str, Any]]:
        """Get issue by cluster_id"""
        results = self.query([('cluster_id', '==', cluster_id)])
        return results[0] if results else None
    
    def get_by_repo(self, repo_full_name: str) -> List[Dict[str, Any]]:
        """Get all issues for a repository"""
        # Get all issues and filter/sort in memory to avoid composite index requirement
        results = self.query([('repo_full_name', '==', repo_full_name)])
        # Sort by created_at in memory
        try:
            from datetime import datetime
            results.sort(
                key=lambda x: x.get('created_at') or datetime.min,
                reverse=True
            )
        except Exception:
            # If sorting fails, return unsorted
            pass
        return results
    
    def get_by_status(self, status: IssueStatus) -> List[Dict[str, Any]]:
        """Get issues by status"""
        return self.query([('status', '==', status.value)])


class PullRequestRepository(BaseRepository):
    """Repository for PullRequest documents"""
    
    def __init__(self):
        super().__init__("pull_requests")
    
    def create_pr(self, pr_data: Dict[str, Any]) -> str:
        """Create a new pull request"""
        pr_data.setdefault('created_at', datetime.utcnow())
        pr_data.setdefault('status', PRStatus.DRAFT.value)
        pr_data.setdefault('developer_approved', False)
        pr_data.setdefault('retry_count', 0)
        pr_data.setdefault('confidence_score', 0.0)
        pr_data.setdefault('tests_passing', False)
        pr_data.setdefault('build_passing', False)
        pr_data.setdefault('lint_passing', False)
        
        # Convert enums to strings
        if 'status' in pr_data and isinstance(pr_data['status'], PRStatus):
            pr_data['status'] = pr_data['status'].value
        
        return self.create(pr_data)
    
    def get_by_cluster_id(self, cluster_id: str) -> Optional[Dict[str, Any]]:
        """Get PR by cluster_id"""
        results = self.query([('cluster_id', '==', cluster_id)])
        return results[0] if results else None
    
    def get_by_issue_id(self, issue_id: str) -> Optional[Dict[str, Any]]:
        """Get PR by issue_id"""
        results = self.query([('issue_id', '==', issue_id)])
        return results[0] if results else None
    
    def get_by_repo(self, repo_full_name: str) -> List[Dict[str, Any]]:
        """Get all PRs for a repository"""
        # Get all PRs and filter/sort in memory to avoid composite index requirement
        results = self.query([('repo_full_name', '==', repo_full_name)])
        # Sort by created_at in memory
        try:
            from datetime import datetime
            results.sort(
                key=lambda x: x.get('created_at') or datetime.min,
                reverse=True
            )
        except Exception:
            # If sorting fails, return unsorted
            pass
        return results
    
    def get_by_status(self, status: PRStatus) -> List[Dict[str, Any]]:
        """Get PRs by status"""
        return self.query([('status', '==', status.value)])


class RepositoryAnalysisRepository(BaseRepository):
    """Repository for RepositoryAnalysis documents"""
    
    def __init__(self):
        super().__init__("repository_analyses")
    
    def create_analysis(self, analysis_data: Dict[str, Any]) -> str:
        """Create a new repository analysis"""
        analysis_data.setdefault('analyzed_at', datetime.utcnow())
        analysis_data.setdefault('default_branch', 'main')
        analysis_data.setdefault('analysis_version', '1.0')
        
        return self.create(analysis_data)
    
    def get_by_repo(self, repo_full_name: str) -> Optional[Dict[str, Any]]:
        """Get analysis by repository full name (unique)"""
        results = self.query([('repo_full_name', '==', repo_full_name)])
        return results[0] if results else None


class PostRepositoryMappingRepository(BaseRepository):
    """Repository for Post-to-Repository mappings"""
    
    def __init__(self):
        super().__init__("post_repository_mappings")
    
    def create_mapping(self, post_id: str, platform: str, repo_full_name: str) -> str:
        """Create a mapping between a post and a repository"""
        mapping_data = {
            "post_id": post_id,
            "platform": platform,
            "repo_full_name": repo_full_name,
            "created_at": datetime.utcnow(),
            "active": True
        }
        # Use post_id + platform as document ID for uniqueness
        doc_id = f"{platform}_{post_id}"
        return self.create(mapping_data, doc_id=doc_id)
    
    def get_repo_by_post(self, post_id: str, platform: str) -> Optional[str]:
        """Get repository full name for a post"""
        doc_id = f"{platform}_{post_id}"
        mapping = self.get_by_id(doc_id)
        if mapping and mapping.get("active", True):
            return mapping.get("repo_full_name")
        return None
    
    def get_posts_by_repo(self, repo_full_name: str) -> List[Dict[str, Any]]:
        """Get all posts mapped to a repository"""
        return self.query([('repo_full_name', '==', repo_full_name), ('active', '==', True)])


# Global repository instances
social_feedback_repo = SocialFeedbackRepository()
feedback_cluster_repo = FeedbackClusterRepository()
github_issue_repo = GitHubIssueRepository()
pull_request_repo = PullRequestRepository()
repository_analysis_repo = RepositoryAnalysisRepository()
post_repository_mapping_repo = PostRepositoryMappingRepository()