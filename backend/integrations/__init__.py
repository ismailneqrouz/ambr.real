"""Integrations — boundary adapters to external systems.

AMBR is a control plane. The AI agents live *outside* it (CrewAI) and workflow
execution lives *outside* it (Temporal). This package holds the client adapters
that talk to those systems. AMBR never implements agent reasoning or workflow
engines itself — it dispatches to, and tracks, external execution.
"""
