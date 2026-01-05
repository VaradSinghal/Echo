"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    
    # Create social_feedback table
    op.create_table(
        'social_feedback',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('platform', sa.String(), nullable=False),
        sa.Column('post_id', sa.String(), nullable=False),
        sa.Column('reply_id', sa.String(), nullable=False),
        sa.Column('author_id', sa.String(), nullable=False),
        sa.Column('author_username', sa.String(), nullable=False),
        sa.Column('text', sa.Text(), nullable=True),
        sa.Column('image_urls', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('screenshot_urls', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('likes', sa.Integer(), nullable=True),
        sa.Column('replies', sa.Integer(), nullable=True),
        sa.Column('reposts', sa.Integer(), nullable=True),
        sa.Column('views', sa.Integer(), nullable=True),
        sa.Column('priority_score', sa.Float(), nullable=True),
        sa.Column('embedding', postgresql.JSONB(), nullable=True),
        sa.Column('status', sa.String(), nullable=True),
        sa.Column('cluster_id', sa.String(), nullable=True),
        sa.Column('raw_json', postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('reply_id')
    )
    
    # Create feedback_clusters table
    op.create_table(
        'feedback_clusters',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('feedback_ids', postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column('average_priority_score', sa.Float(), nullable=True),
        sa.Column('total_engagement', sa.Integer(), nullable=True),
        sa.Column('issue_title', sa.String(), nullable=True),
        sa.Column('issue_description', sa.Text(), nullable=True),
        sa.Column('expected_behavior', sa.Text(), nullable=True),
        sa.Column('actual_behavior', sa.Text(), nullable=True),
        sa.Column('representative_quotes', postgresql.ARRAY(sa.Text()), nullable=True),
        sa.Column('referenced_screenshots', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('probable_affected_files', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('github_issue_number', sa.Integer(), nullable=True),
        sa.Column('github_issue_url', sa.String(), nullable=True),
        sa.Column('github_repo_full_name', sa.String(), nullable=True),
        sa.Column('status', sa.String(), nullable=True),
        sa.Column('developer_approved', sa.Boolean(), nullable=True),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create github_issues table
    op.create_table(
        'github_issues',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('cluster_id', sa.String(), nullable=True),
        sa.Column('repo_full_name', sa.String(), nullable=False),
        sa.Column('issue_number', sa.Integer(), nullable=True),
        sa.Column('issue_url', sa.String(), nullable=True),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('social_feedback_ids', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('social_thread_urls', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('status', sa.String(), nullable=True),
        sa.Column('developer_approved', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['cluster_id'], ['feedback_clusters.id'])
    )
    
    # Create pull_requests table
    op.create_table(
        'pull_requests',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('cluster_id', sa.String(), nullable=True),
        sa.Column('issue_id', sa.String(), nullable=True),
        sa.Column('repo_full_name', sa.String(), nullable=False),
        sa.Column('pr_number', sa.Integer(), nullable=True),
        sa.Column('pr_url', sa.String(), nullable=True),
        sa.Column('branch_name', sa.String(), nullable=True),
        sa.Column('title', sa.String(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('implementation_plan', sa.Text(), nullable=True),
        sa.Column('modified_files', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('test_files', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('verification_result', postgresql.JSONB(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=True),
        sa.Column('build_output', sa.Text(), nullable=True),
        sa.Column('test_output', sa.Text(), nullable=True),
        sa.Column('lint_output', sa.Text(), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('tests_passing', sa.Boolean(), nullable=True),
        sa.Column('build_passing', sa.Boolean(), nullable=True),
        sa.Column('lint_passing', sa.Boolean(), nullable=True),
        sa.Column('status', sa.String(), nullable=True),
        sa.Column('developer_approved', sa.Boolean(), nullable=True),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create repository_analyses table
    op.create_table(
        'repository_analyses',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('repo_full_name', sa.String(), nullable=False),
        sa.Column('repo_url', sa.String(), nullable=True),
        sa.Column('default_branch', sa.String(), nullable=True),
        sa.Column('primary_language', sa.String(), nullable=True),
        sa.Column('languages', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('framework', sa.String(), nullable=True),
        sa.Column('build_system', sa.String(), nullable=True),
        sa.Column('test_framework', sa.String(), nullable=True),
        sa.Column('package_manager', sa.String(), nullable=True),
        sa.Column('config_files', postgresql.JSONB(), nullable=True),
        sa.Column('source_directories', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('test_directories', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('dependencies', postgresql.JSONB(), nullable=True),
        sa.Column('dev_dependencies', postgresql.JSONB(), nullable=True),
        sa.Column('analyzed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('analysis_version', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('repo_full_name')
    )


def downgrade() -> None:
    op.drop_table('repository_analyses')
    op.drop_table('pull_requests')
    op.drop_table('github_issues')
    op.drop_table('feedback_clusters')
    op.drop_table('social_feedback')
    op.execute("DROP EXTENSION IF EXISTS vector")

