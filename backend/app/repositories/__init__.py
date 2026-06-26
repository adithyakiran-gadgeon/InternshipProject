"""Repository layer — the ONLY place that touches the database (SQLAlchemy).

Each repository wraps a `Session` and exposes intent-revealing methods so the
controller layer never builds queries directly.
"""
