# -*- coding: utf-8 -*-
"""add customer_id to products

Revision ID: 20260509_230000
Revises: 20250419_104500
Create Date: 2026-05-09 23:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = '20260509_230000'
down_revision = '20250419_104500'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('products', sa.Column('customer_id', sa.Integer(), nullable=True, comment='客户ID'))
    op.create_index('idx_product_customer', 'products', ['customer_id'], unique=False)
    op.create_foreign_key('fk_products_customer_id_customers', 'products', 'customers', ['customer_id'], ['id'])


def downgrade() -> None:
    op.drop_constraint('fk_products_customer_id_customers', 'products', type_='foreignkey')
    op.drop_index('idx_product_customer', table_name='products')
    op.drop_column('products', 'customer_id')
