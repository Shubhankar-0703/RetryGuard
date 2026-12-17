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
from retryguard.lab.resilient_client import (
    call_resilient_dependency
)

from retryguard.resilience.settings import ResilienceSettings
from retryguard.resilience.manager import ResilienceManager
from retryguard.resilience.deadline import (
    Deadline,
    DeadlineExceeded,
    DEADLINE_HEADER
)


class FailureSettings(BaseModel):

    failure_probability: float = Field(
        default=0.0, ge=0, le=1
    )

    latency_ms: int = Field(
        default=0, ge=0, le=60000
    )


def create_service(
    service_name: str,
    config_path: str = "configs/services.yaml",
    resilience_settings: ResilienceSettings | None = None
):

    config = load_config(config_path)

    if service_name not in config["services"]:
        raise ValueError(f"Unknown service: {service_name}")

    dependencies = config["services"][service_name].get(
        "dependencies", []
    )

    metrics = ServiceMetrics()
    settings = FailureSettings()

    manager = ResilienceManager(resilience_settings)

    runtime = manager.settings

    @asynccontextmanager
    async def lifespan(app):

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

        return {
            "service": service_name,
            "status": "reset"
        }

    @app.get("/resilience")
    async def get_resilience():

        return {
            "service": service_name,
            **manager.snapshot()
        }

    @app.post("/resilience/reset")
    async def reset_resilience():

        manager.reset()

        return {
            "service": service_name,
            "status": "reset"
        }

    @app.get("/settings")
    async def get_settings():

        return settings.model_dump()

    @app.post("/settings")
    async def update_settings(new_settings: FailureSettings):

        settings.failure_probability = (
            new_settings.failure_probability
        )

        settings.latency_ms = new_settings.latency_ms

        return settings.model_dump()

    @app.get("/process")
    async def process(request: Request):

        start = time.perf_counter()

        trace_id = (
            request.headers.get("X-Trace-ID")
            or str(uuid4())
        )

        metrics.received_requests += 1

        deadline = None

        def failure(reason, status_code=503, results=None):

            payload = {
                "service": service_name,
                "trace_id": trace_id,
                "success": False,
                "error": reason
            }

            if results is not None:
                payload["dependencies"] = results

            return JSONResponse(
                status_code=status_code,
                content=payload
            )

        async def execute():

            if settings.latency_ms > 0:

                await asyncio.sleep(
                    settings.latency_ms / 1000
                )

            if deadline is not None:
                deadline.ensure_active()

            if random.random() < settings.failure_probability:

                return failure("injected failure")

            if runtime.enabled:

                results = await asyncio.gather(*[
                    call_resilient_dependency(
                        client=request.app.state.client,
                        service=dependency["service"],
                        retries=dependency["retries"],
                        timeout_ms=dependency["timeout_ms"],
                        trace_id=trace_id,
                        metrics=metrics,
                        manager=manager,
                        deadline=deadline
                    )
                    for dependency in dependencies
                ])

            else:

                results = await asyncio.gather(*[
                    call_dependency(
                        client=request.app.state.client,
                        service=dependency["service"],
                        retries=dependency["retries"],
                        timeout_ms=dependency["timeout_ms"],
                        trace_id=trace_id,
                        metrics=metrics
                    )
                    for dependency in dependencies
                ])

            if any(not result["success"] for result in results):

                return failure(
                    "dependency failure",
                    results=results
                )

            return {
                "service": service_name,
                "trace_id": trace_id,
                "success": True,
                "dependencies": results
            }

        completed_successfully = False

        try:

            if runtime.enabled:

                local_deadline = Deadline.from_timeout(
                    runtime.deadline_ms
                )

                incoming = request.headers.get(
                    DEADLINE_HEADER
                )

                if incoming is not None:

                    try:
                        incoming_deadline = Deadline.from_header(
                            incoming
                        )

                    except ValueError:

                        return failure(
                            "invalid deadline header",
                            status_code=400
                        )

                    deadline = Deadline(
                        min(
                            local_deadline.deadline_ms,
                            incoming_deadline.deadline_ms
                        )
                    )

                else:

                    deadline = local_deadline

                deadline.ensure_active()

                async with asyncio.timeout(
                    deadline.remaining_ms / 1000
                ):

                    response = await execute()

            else:

                response = await execute()

            completed_successfully = isinstance(response, dict)

            return response

        except (DeadlineExceeded, TimeoutError):

            return failure(
                "deadline exceeded",
                status_code=504
            )

        finally:

            if completed_successfully:

                metrics.successful_requests += 1

            else:

                metrics.failed_requests += 1

            metrics.total_latency_ms += (
                time.perf_counter() - start
            ) * 1000

    return app
