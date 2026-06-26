"""Controller layer — business logic / orchestration.

Controllers sit between the thin HTTP routes and the repository + service
layers. They own validation, orchestration, and the rules of each use-case,
and may raise HTTPException for client-facing errors.
"""
