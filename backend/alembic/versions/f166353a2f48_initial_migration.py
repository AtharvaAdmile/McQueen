"""Initial migration

Revision ID: f166353a2f48
Revises: 
Create Date: 2026-02-27 07:09:56.547969

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import pgvector

# revision identifiers, used by Alembic.
revision: str = 'f166353a2f48'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable pgvector
    op.execute('CREATE EXTENSION IF NOT EXISTS vector;')

    # Create Enums
    sa.Enum('paper', 'tool', 'model', 'dataset', 'framework', 'article', name='resourcecategory').create(op.get_bind())
    sa.Enum('critical', 'high', 'medium', 'low', name='resourcepriority').create(op.get_bind())
    sa.Enum('unread', 'reading', 'summarized', 'published', name='resourcestatus').create(op.get_bind())
    sa.Enum('twitter', 'linkedin', 'medium', 'all', name='platform').create(op.get_bind())
    sa.Enum('thread', 'post', 'article', 'carousel', 'tutorial', name='contenttype').create(op.get_bind())
    sa.Enum('idea', 'drafting', 'review', 'scheduled', 'published', name='ideastatus').create(op.get_bind())
    sa.Enum('running', 'completed', 'failed', name='scrapestatus').create(op.get_bind())

    # Create tags table
    op.create_table(
        'tags',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=True),
        sa.Column('color', sa.String(length=7), nullable=True),
        sa.Column('usage_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tags_name'), 'tags', ['name'], unique=True)

    # Create resources table
    op.create_table(
        'resources',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('url', sa.String(length=2000), nullable=False),
        sa.Column('source', sa.String(length=100), nullable=False),
        sa.Column('category', postgresql.ENUM('paper', 'tool', 'model', 'dataset', 'framework', 'article', name='resourcecategory', create_type=False), nullable=False),
        sa.Column('priority', postgresql.ENUM('critical', 'high', 'medium', 'low', name='resourcepriority', create_type=False), nullable=False),
        sa.Column('status', postgresql.ENUM('unread', 'reading', 'summarized', 'published', name='resourcestatus', create_type=False), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('raw_content', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('authors', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('published_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('date_added', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('date_modified', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('metadata_json', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('embedding', pgvector.sqlalchemy.Vector(1536), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('url')
    )
    op.create_index(op.f('ix_resources_title'), 'resources', ['title'], unique=False)
    op.create_index(op.f('ix_resources_date_added'), 'resources', ['date_added'], unique=False)
    # Custom indexes
    op.execute('CREATE INDEX ix_resources_metadata_gin ON resources USING gin (metadata_json);')
    op.execute('CREATE INDEX ix_resources_cat_prio_date ON resources (category, priority, date_added);')

    # Create resource_tags table
    op.create_table(
        'resource_tags',
        sa.Column('resource_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tag_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('auto_generated', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(['resource_id'], ['resources.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('resource_id', 'tag_id')
    )

    # Create content_ideas table
    op.create_table(
        'content_ideas',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('resource_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(length=500), nullable=False),
        sa.Column('platform', postgresql.ENUM('twitter', 'linkedin', 'medium', 'all', name='platform', create_type=False), nullable=False),
        sa.Column('content_type', postgresql.ENUM('thread', 'post', 'article', 'carousel', 'tutorial', name='contenttype', create_type=False), nullable=False),
        sa.Column('draft', sa.Text(), nullable=True),
        sa.Column('status', postgresql.ENUM('idea', 'drafting', 'review', 'scheduled', 'published', name='ideastatus', create_type=False), nullable=False),
        sa.Column('scheduled_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('published_url', sa.String(length=2000), nullable=True),
        sa.Column('ai_generated', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['resource_id'], ['resources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

    # Create scrape_logs table
    op.create_table(
        'scrape_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source', sa.String(length=100), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', postgresql.ENUM('running', 'completed', 'failed', name='scrapestatus', create_type=False), nullable=False),
        sa.Column('resources_found', sa.Integer(), server_default='0', nullable=False),
        sa.Column('resources_new', sa.Integer(), server_default='0', nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('scrape_logs')
    op.drop_table('content_ideas')
    op.drop_table('resource_tags')
    
    op.execute('DROP INDEX IF EXISTS ix_resources_cat_prio_date;')
    op.execute('DROP INDEX IF EXISTS ix_resources_metadata_gin;')
    op.drop_index(op.f('ix_resources_date_added'), table_name='resources')
    op.drop_index(op.f('ix_resources_title'), table_name='resources')
    op.drop_table('resources')
    
    op.drop_index(op.f('ix_tags_name'), table_name='tags')
    op.drop_table('tags')

    sa.Enum(name='resourcecategory').drop(op.get_bind())
    sa.Enum(name='resourcepriority').drop(op.get_bind())
    sa.Enum(name='resourcestatus').drop(op.get_bind())
    sa.Enum(name='platform').drop(op.get_bind())
    sa.Enum(name='contenttype').drop(op.get_bind())
    sa.Enum(name='ideastatus').drop(op.get_bind())
    sa.Enum(name='scrapestatus').drop(op.get_bind())
