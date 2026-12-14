"""add mold_jobs table

Saved topographic mold designs for the Mold Designer utility. A row is the
recipe (resolved area + settings) plus the preview picture; the STLs are
regenerated on download rather than stored, so this table stays small.

Revision ID: c8d9e0f1a2b3
Revises: b7c8d9e0f1a2
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c8d9e0f1a2b3'
down_revision: Union[str, None] = 'b7c8d9e0f1a2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mold_jobs',
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('place_query', sa.String(length=300), nullable=True),
        sa.Column('miles', sa.Float(), nullable=True),
        # The resolved area, which is what a regeneration uses. Not the place
        # name: Nominatim's top answer for a name can change.
        sa.Column('bbox_west', sa.Float(), nullable=False),
        sa.Column('bbox_south', sa.Float(), nullable=False),
        sa.Column('bbox_east', sa.Float(), nullable=False),
        sa.Column('bbox_north', sa.Float(), nullable=False),
        sa.Column('settings_json', sa.Text(), nullable=False),
        sa.Column('info_json', sa.Text(), nullable=True),
        sa.Column('preview_key', sa.String(length=500), nullable=True),
        sa.Column('preview_bytes', sa.Integer(), nullable=True),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_by', sa.Uuid(), nullable=True),
        sa.Column('updated_by', sa.Uuid(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    # The inventory lists newest first, and that is the only way it is read.
    op.create_index('ix_mold_jobs_created_at', 'mold_jobs', ['created_at'])


def downgrade() -> None:
    op.drop_index('ix_mold_jobs_created_at', table_name='mold_jobs')
    op.drop_table('mold_jobs')
