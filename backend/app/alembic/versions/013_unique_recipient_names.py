"""unique organization names; email and domain indexes also ignore spaces

- dmca_recipient: existing names are cleaned like the app does (trimmed, repeated
  spaces collapsed), then a unique index on the lowercased name. Fails if two
  organizations already have the same name: rename or merge them first.
- dmca_recipient_email and dmca_domain: the unique indexes now trim too, so a
  direct INSERT of " abuse@x.com" can't duplicate "abuse@x.com".

Revision ID: 013
Revises: 012
Create Date: 2026-12-02

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "013"
down_revision = "012"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        r"UPDATE dmca_recipient SET name = regexp_replace(trim(name), '\s+', ' ', 'g')"
    )
    op.create_index(
        "uq_dmca_recipient_lower_name",
        "dmca_recipient",
        [sa.literal_column(r"lower(regexp_replace(trim(name), '\s+', ' ', 'g'))")],
        unique=True,
    )

    op.drop_index(
        "uq_dmca_recipient_email_lower_address_type", table_name="dmca_recipient_email"
    )
    op.create_index(
        "uq_dmca_recipient_email_lower_address_type",
        "dmca_recipient_email",
        [sa.literal_column("lower(trim(address))"), "email_type"],
        unique=True,
    )

    op.drop_index("uq_dmca_domain_lower_domain", table_name="dmca_domain")
    op.create_index(
        "uq_dmca_domain_lower_domain",
        "dmca_domain",
        [sa.literal_column("lower(trim(domain))")],
        unique=True,
    )


def downgrade():
    # the cleaned names stay as they are
    op.drop_index("uq_dmca_domain_lower_domain", table_name="dmca_domain")
    op.create_index(
        "uq_dmca_domain_lower_domain",
        "dmca_domain",
        [sa.literal_column("lower(domain)")],
        unique=True,
    )

    op.drop_index(
        "uq_dmca_recipient_email_lower_address_type", table_name="dmca_recipient_email"
    )
    op.create_index(
        "uq_dmca_recipient_email_lower_address_type",
        "dmca_recipient_email",
        [sa.literal_column("lower(address)"), "email_type"],
        unique=True,
    )

    op.drop_index("uq_dmca_recipient_lower_name", table_name="dmca_recipient")
