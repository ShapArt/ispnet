from __future__ import annotations

import json
import logging
import time
import uuid

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("ispnet.request")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Adds correlation id, duration header, and structured access logs."""

    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        start = time.perf_counter()
        request.state.correlation_id = correlation_id

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = int((time.perf_counter() - start) * 1000)
            logger.exception(
                json.dumps(
                    {
                        "event": "request_failed",
                        "request_id": correlation_id,
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": 500,
                        "duration_ms": duration_ms,
                        "client_ip": request.client.host if request.client else None,
                    }
                )
            )
            raise

        duration_ms = int((time.perf_counter() - start) * 1000)
        response.headers["x-request-id"] = correlation_id
        response.headers["x-process-time-ms"] = str(duration_ms)
        logger.info(
            json.dumps(
                {
                    "event": "request_completed",
                    "request_id": correlation_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                    "client_ip": request.client.host if request.client else None,
                }
            )
        )
        return response
