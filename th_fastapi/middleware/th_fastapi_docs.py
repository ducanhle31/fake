from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

class OdooDocsAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):

        path = request.url.path

        # Chặn docs, redoc, openapi.json
        if path.endswith("/docs") or path.endswith("/redoc") or path.endswith("/openapi.json"):

            session_id = request.cookies.get("session_id")
            if not session_id:
                raise HTTPException(status_code=401, detail="Login required")

        return await call_next(request)
