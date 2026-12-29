"""Characterise execution boundaries of the existing callable adapters."""

import asyncio
import threading

import pytest

from tendril.utils.asyncif import (
    AsyncLoopContext,
    run_callable_async,
    run_callable_blocking,
)


async def execution_site() -> tuple[int, asyncio.AbstractEventLoop]:
    return threading.get_ident(), asyncio.get_running_loop()


def test_blocking_sync_call_stays_on_caller_thread() -> None:
    assert run_callable_blocking(threading.get_ident) == threading.get_ident()


def test_context_can_reuse_a_loop_bound_resource() -> None:
    async def create() -> asyncio.Future[int]:
        return asyncio.get_running_loop().create_future()

    async def consume(resource: asyncio.Future[int]) -> int:
        loop = asyncio.get_running_loop()
        assert resource.get_loop() is loop
        loop.call_soon(resource.set_result, 42)
        return await resource

    with AsyncLoopContext() as loop:
        resource = run_callable_blocking(create)
        assert resource.get_loop() is loop
        assert run_callable_blocking(consume, resource) == 42
    assert loop.is_closed()


@pytest.mark.asyncio
async def test_native_async_callback_uses_host_loop() -> None:
    assert await run_callable_async(execution_site) == (
        threading.get_ident(),
        asyncio.get_running_loop(),
    )


@pytest.mark.asyncio
async def test_blocking_bridge_runs_elsewhere_but_blocks_host() -> None:
    host = asyncio.get_running_loop()
    resumed = asyncio.Event()
    host.call_soon(resumed.set)

    worker, inner = run_callable_blocking(execution_site)
    assert worker != threading.get_ident()
    assert inner is not host
    assert not resumed.is_set()

    await asyncio.sleep(0)
    assert resumed.is_set()


def test_blocking_call_accepts_a_sync_factory_returning_a_coroutine() -> None:
    thread, loop = run_callable_blocking(lambda: execution_site())
    assert thread == threading.get_ident()
    assert loop.is_closed()
