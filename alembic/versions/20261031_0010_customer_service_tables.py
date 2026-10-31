"""customer service relational tables

Revision ID: 20261031_0010
Revises: 20261031_0009
Create Date: 2026-10-31
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261031_0010"
down_revision: Union[str, None] = "20261031_0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "customers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("customer_no", sa.String(50), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("tier", sa.String(50), nullable=False, server_default="standard"),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column(
            "data",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("customer_no", name="uq_customers_customer_no"),
    )
    op.create_index("ix_customers_customer_no", "customers", ["customer_no"])

    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("order_no", sa.String(50), nullable=False),
        sa.Column("customer_no", sa.String(50), nullable=False),
        sa.Column("product_name", sa.String(300), nullable=False),
        sa.Column("tracking_no", sa.String(100), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="created"),
        sa.Column(
            "data",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["customer_no"], ["customers.customer_no"], name="fk_orders_customer_no"),
        sa.UniqueConstraint("order_no", name="uq_orders_order_no"),
    )
    op.create_index("ix_orders_order_no", "orders", ["order_no"])
    op.create_index("ix_orders_customer_no", "orders", ["customer_no"])
    op.create_index("ix_orders_tracking_no", "orders", ["tracking_no"])

    op.create_table(
        "logistics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tracking_no", sa.String(100), nullable=False),
        sa.Column("carrier", sa.String(100), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("current_location", sa.String(200), nullable=True),
        sa.Column("stalled_days", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "data",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("tracking_no", name="uq_logistics_tracking_no"),
    )
    op.create_index("ix_logistics_tracking_no", "logistics", ["tracking_no"])

    op.create_table(
        "tickets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("ticket_no", sa.String(50), nullable=False),
        sa.Column("customer_no", sa.String(50), nullable=False),
        sa.Column("order_no", sa.String(50), nullable=True),
        sa.Column("subject", sa.String(300), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="open"),
        sa.Column("category", sa.String(50), nullable=True),
        sa.Column(
            "data",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["customer_no"], ["customers.customer_no"], name="fk_tickets_customer_no"),
        sa.UniqueConstraint("ticket_no", name="uq_tickets_ticket_no"),
    )
    op.create_index("ix_tickets_ticket_no", "tickets", ["ticket_no"])
    op.create_index("ix_tickets_customer_no", "tickets", ["customer_no"])

    op.create_table(
        "ticket_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("ticket_no", sa.String(50), nullable=False),
        sa.Column("sender_type", sa.String(30), nullable=False),
        sa.Column("sender_name", sa.String(100), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "data",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["ticket_no"],
            ["tickets.ticket_no"],
            name="fk_ticket_messages_ticket_no",
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_ticket_messages_ticket_no", "ticket_messages", ["ticket_no"])


def downgrade() -> None:
    op.drop_index("ix_ticket_messages_ticket_no", table_name="ticket_messages")
    op.drop_table("ticket_messages")
    op.drop_index("ix_tickets_customer_no", table_name="tickets")
    op.drop_index("ix_tickets_ticket_no", table_name="tickets")
    op.drop_table("tickets")
    op.drop_index("ix_logistics_tracking_no", table_name="logistics")
    op.drop_table("logistics")
    op.drop_index("ix_orders_tracking_no", table_name="orders")
    op.drop_index("ix_orders_customer_no", table_name="orders")
    op.drop_index("ix_orders_order_no", table_name="orders")
    op.drop_table("orders")
    op.drop_index("ix_customers_customer_no", table_name="customers")
    op.drop_table("customers")
