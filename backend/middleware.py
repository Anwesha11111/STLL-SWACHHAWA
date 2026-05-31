import time
import logging
from typing import Callable
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


class RequestMetricsMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start_time = time.time()
        path = scope["path"]
        method = scope["method"]

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status_code = message["status"]
                elapsed_ms = (time.time() - start_time) * 1000
                logging.info(
                    "HTTP %s %s -> %s (%.2fms)",
                    method,
                    path,
                    status_code,
                    elapsed_ms,
                )
            await send(message)

        await self.app(scope, receive, send_wrapper)
