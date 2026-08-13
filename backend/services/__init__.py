"""Domain & platform services.

Services hold business logic and orchestrate repositories + the event bus. They
receive their dependencies by constructor injection (see `backend/bootstrap.py`)
and never construct their own storage — that is what keeps them storage-agnostic
and testable. Services expose their behaviour to the rest of the system through
the internal SDK (Part 10).
"""
