"""AMBR backend core kernel.

The core package holds cross-cutting primitives that every other layer depends
on: the request context, configuration, structured logging, and the error
taxonomy. Core must not import from services, api, or repositories — dependencies
point *inward* toward core, never outward.
"""
