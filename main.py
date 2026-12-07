"""Entrada do servidor: uvicorn main:app --host 0.0.0.0 --port 8080."""

from digital_shadow.app import app

__all__ = ["app"]
