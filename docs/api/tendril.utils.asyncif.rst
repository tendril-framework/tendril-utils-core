Callable execution
==================

Use the async adapter from a running event loop. It dispatches ordinary
callables to the default executor and awaits an awaitable result once.
Exceptions propagate to the caller.

.. code-block:: python

   import asyncio
   from tendril.utils.asyncif import run_callable_async

   async def main():
       assert await run_callable_async(sum, [2, 3]) == 5

   asyncio.run(main())

The blocking adapter waits even when called inside a running loop. Use
the context manager only from synchronous code. Finish work with loop-bound
objects before the context closes. Nested contexts raise RuntimeError.

.. automodule:: tendril.utils.asyncif
   :members: run_callable_async, run_callable_blocking, AsyncLoopContext
