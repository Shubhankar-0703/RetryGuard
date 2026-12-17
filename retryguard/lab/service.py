import asyncio
import random
import time

from contextlib import asynccontextmanager
from uuid import uuid4

import httpx

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from retryguard.config import load_config
from retryguard.lab.metrics import ServiceMetrics
from retryguard.lab.client import call_dependency


class FailureSettings(BaseModel):

    failure_probability: float = Field(
        default=0.0,
        ge=0,
        le=1
    )

    latency_ms: int = Field(
        default=0,
        ge=0,
        le=60000
    )


def create_service(
    service_name: str,
    config_path: str = "configs/services.yaml"
) -> FastAPI:

    config = load_config(config_path)

    if service_name not in config["services"]:
        raise ValueError(f"Unknown service: {service_name}")

    dependencies = config["services"][service_name].get(
        "dependencies", []
    )

    metrics = ServiceMetrics()
    settings = FailureSettings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):

        async with httpx.AsyncClient() as client:
            app.state.client = client
            yield

    app = FastAPI(
        title=f"RetryGuard - {service_name}",
        lifespan=lifespan
    )

    @app.get("/health")
    async def health():

        return {
            "service": service_name,
            "status": "healthy"
        }

    @app.get("/metrics")
    async def get_metrics():

        return {
            "service": service_name,
            **metrics.snapshot()
        }

    @app.post("/metrics/reset")
    async def reset_metrics():

        metrics.reset()

        return {"status": "reset"}

    @app.get("/settings")
    async def get_settings():

        return settings.model_dump()

    @app.post("/settings")
    async def update_settings(new_settings: FailureSettings):

        settings.failure_probability = (
            new_settings.failure_probability
        )

        settings.latency_ms = new_settings.latency_ms

        return {
            "service": service_name,
            **settings.model_dump()
        }

    @app.get("/process")
    async def process(request: Request):

        start = time.perf_counter()

        trace_id = request.headers.get(
            "X-Trace-ID",
            str(uuid4())
        )

        metrics.received_requests += 1

        try:

            if settings.latency_ms:

                await asyncio.sleep(
                    settings.latency_ms / 1000
                )

            if random.random() < settings.failure_probability:

                metrics.failed_requests += 1

                return JSONResponse(
                    status_code=503,
                    content={
                        "service": service_name,
                        "trace_id": trace_id,
                        "error": "Injected failure"
                    }
                )

            results = await asyncio.gather(*[
                call_dependency(
                    client=request.app.state.client,
                    service=dependency["service"],
                    retries=dependency.get("retries", 0),
                    timeout_ms=dependency.get("timeout_ms", 1000),
                    trace_id=trace_id,
                    metrics=metrics
                )
                for dependency in dependencies
            ])

            if not all(result["success"] for result in results):

                metrics.failed_requests += 1

                return JSONResponse(
                    status_code=503,
                    content={
                        "service": service_name,
                        "trace_id": trace_id,
                        "dependencies": results
                    }
                )

            metrics.successful_requests += 1

            return {
                "service": service_name,
                "trace_id": trace_id,
                "status": "success",
                "dependencies": results
            }

        finally:

            metrics.total_latency_ms += (
                time.perf_counter() - start
            ) * 1000

    return app
