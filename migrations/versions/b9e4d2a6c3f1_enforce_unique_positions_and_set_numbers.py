"""Enforce unique exercise positions and set numbers (NFR-11)

Revision ID: b9e4d2a6c3f1
Revises: 7a3d5f9e2b16
Create Date: 2026-12-03 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b9e4d2a6c3f1'
down_revision = '7a3d5f9e2b16'
branch_labels = None
depends_on = None


# (table, parent column, number column, constraint name)
RULES = [
    ('workout_template_exercises', 'template_id', 'order_index', 'uq_wte_template_position'),
    ('workout_session_exercises', 'session_id', 'order_index', 'uq_wse_session_position'),
    ('set_entries', 'session_exercise_id', 'set_number', 'uq_set_entries_set_number'),
]

# Same idea as app.models.TEMPORARY_NUMBER_OFFSET: a number far above any real one.
TEMPORARY_NUMBER_OFFSET = 100000


def renumber_existing_rows(table, parent, number):
    """Number each parent's rows 1, 2, 3... in their current order.

    The app already keeps the numbers in order, so this normally changes nothing.
    It is here so the upgrade cannot fail on an older database that has a
    duplicate. Rows with the same number keep the order they were added in (id).
    """
    connection = op.get_bind()
    rows = connection.execute(sa.text(
        f'SELECT id, {parent}, {number} FROM {table} ORDER BY {parent}, {number}, id'
    )).fetchall()

    wanted = {}  # id -> the number it should have
    current_parent, count = None, 0
    for row_id, parent_id, _ in rows:
        if parent_id != current_parent:
            current_parent, count = parent_id, 0
        count += 1
        wanted[row_id] = count

    to_change = [(row_id, wanted[row_id]) for row_id, _, old in rows if old != wanted[row_id]]
    update = sa.text(f'UPDATE {table} SET {number} = :value WHERE id = :row_id')
    # Two passes, so no two rows share a number halfway through.
    for row_id, value in to_change:
        connection.execute(update, {'value': TEMPORARY_NUMBER_OFFSET + value, 'row_id': row_id})
    for row_id, value in to_change:
        connection.execute(update, {'value': value, 'row_id': row_id})


def upgrade():
    for table, parent, number, name in RULES:
        renumber_existing_rows(table, parent, number)
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.create_unique_constraint(name, [parent, number])


def downgrade():
    for table, _, _, name in reversed(RULES):
        with op.batch_alter_table(table, schema=None) as batch_op:
            batch_op.drop_constraint(name, type_='unique')
