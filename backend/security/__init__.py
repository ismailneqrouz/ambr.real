"""Security primitives: permission catalog, RBAC, credential hashing, tokens.

This layer defines *what* the permissions are and *how* identity is proven. The
runtime decision "may this actor do this now?" lives in the PermissionService
(services layer), which consumes the catalog defined here.
"""
