"""
Async helper utilities for Celery tasks
"""
import asyncio


def run_async(coro):
    """Helper to run async functions in sync context (for Celery tasks)"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)
