"""API v1 routers.

Versioning is explicit in the URL (`/api/v1/...`). A future v2 adds a sibling
package and mounts alongside v1, so old clients keep working while the contract
evolves — the domain services underneath are shared and unversioned.
"""
