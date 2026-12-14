"""Pydantic schemas for health check endpoints."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response payload for application liveness check."""

    status: str
    service: str
    version: str
    environment: str


class DatabaseHealthResponse(BaseModel):
    """Response payload for database connectivity check."""

    status: str
    database: str
    dialect: str
