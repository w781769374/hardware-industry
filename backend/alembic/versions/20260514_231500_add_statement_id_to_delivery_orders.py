# -*- coding: utf-8 -*-
"""add statement_id to delivery_orders

Revision ID: 20260514_231500
Revises: 20260509_230000
Create Date: 2026-05-14 23:15:00

"""
from alembic import op
import sqlalchemy as sa


revision = '20260514_231500'
down_revision = '20260509_230000'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'delivery_orders',
        sa.Column('statement_id', sa.Integer(), nullable=True, comment='对账单ID'),
    )
    op.create_index('idx_delivery_statement', 'delivery_orders', ['statement_id'], unique=False)
    op.create_foreign_key(
        'fk_delivery_orders_statement_id_statements',
        'delivery_orders',
        'statements',
        ['statement_id'],
        ['id'],
    )


def downgrade() -> None:
    op.drop_constraint('fk_delivery_orders_statement_id_statements', 'delivery_orders', type_='foreignkey')
    op.drop_index('idx_delivery_statement', table_name='delivery_orders')
    op.drop_column('delivery_orders', 'statement_id')
