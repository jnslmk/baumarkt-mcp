"""Regression tests for the 2026-11-30 wedge: one hung renderer must not hold
the browser gate, a pool slot or a cleanup path forever."""

from __future__ import annotations

import asyncio
import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from baumarkt_mcp import browser, server


class _HangingRetailer:
    async def search(self, *_a, **_kw):
        await asyncio.Event().wait()


class DeadlineTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        server._browser_gate = asyncio.Semaphore(1)
        server._browser = MagicMock(ready=True)

    async def asyncTearDown(self) -> None:
        server._browser_gate = None
        server._browser = None
        server._inflight.clear()
        server._circuit.reset()

    async def test_hung_browser_search_times_out_and_frees_the_gate(self) -> None:
        with (
            patch.object(server, "RETAILER_TIMEOUT_S", 0.05),
            patch.dict(server._RETAILERS, {"globus": _HangingRetailer()}),
        ):
            with self.assertRaises(server.RetailerTimeout):
                await server._search_one("globus", "x", None, 5)
        self.assertFalse(server._browser_gate.locked())
        self.assertEqual(server._inflight, {})

    async def test_fan_out_reports_the_timeout_as_a_retailer_error(self) -> None:
        with (
            patch.object(server, "RETAILER_TIMEOUT_S", 0.05),
            patch.dict(server._RETAILERS, {"globus": _HangingRetailer()}),
        ):
            outcome = await server._degrade(
                "globus", server._search_one("globus", "x", None, 5)
            )
        self.assertIn("timed out", outcome["error"])

    async def test_fan_out_budget_cancels_slow_retailer_and_keeps_fast_results(self) -> None:
        class _FastRetailer:
            async def search(self, *_a, **_kw):
                return [
                    server.Product(
                        retailer="obi",
                        id="1",
                        name="Schrauben",
                        brand=None,
                        gtin=None,
                        price=4.99,
                        currency="EUR",
                        availability="in_stock",
                        url="https://www.obi.de/p/1",
                        image=None,
                        store_pickup=None,
                    )
                ]

        with (
            patch.object(server, "FANOUT_TIMEOUT_S", 0.05),
            patch.object(server, "RETAILER_TIMEOUT_S", 5.0),
            patch.dict(
                server._RETAILERS,
                {"obi": _FastRetailer(), "globus": _HangingRetailer()},
            ),
        ):
            results, errors = await server._collect(
                [
                    ("obi", server._search_one("obi", "x", None, 5)),
                    ("globus", server._search_one("globus", "x", None, 5)),
                ],
                timeout_s=server.FANOUT_TIMEOUT_S,
            )
        self.assertEqual([r["retailer"] for r in results], ["obi"])
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["retailer"], "globus")
        self.assertIn("fan-out budget exceeded", errors[0]["error"])
        self.assertFalse(server._browser_gate.locked())
        self.assertEqual(server._inflight, {})

    async def test_circuit_breaker_opens_fails_fast_and_recovers(self) -> None:
        calls = 0

        class _FlakyRetailer:
            fail = True

            async def search(self, *_a, **_kw):
                nonlocal calls
                calls += 1
                if self.fail:
                    raise RuntimeError("boom")
                return []

        flaky = _FlakyRetailer()
        with (
            patch.object(server, "CIRCUIT_FAILURES", 2),
            patch.object(server, "CIRCUIT_COOLDOWN_S", 0.05),
            patch.dict(server._RETAILERS, {"obi": flaky}),
        ):
            for _ in range(2):
                out = await server._degrade("obi", server._search_one("obi", "x", None, 5))
                self.assertIn("boom", out["error"])
            self.assertEqual(calls, 2)

            # While open, the adapter is not invoked at all.
            fast_fail = await server._degrade("obi", server._search_one("obi", "x", None, 5))
            self.assertIn("circuit open", fast_fail["error"])
            self.assertEqual(calls, 2)

            # After cooldown, one half-open probe succeeds and closes the circuit.
            await asyncio.sleep(0.06)
            flaky.fail = False
            ok = await server._degrade("obi", server._search_one("obi", "x", None, 5))
            self.assertIsNone(ok["error"])
            self.assertEqual(calls, 3)

    async def test_healthz_turns_red_only_when_a_call_outlives_its_deadline(self) -> None:
        self.assertEqual((await server.healthz(None)).status_code, 200)
        server._inflight[1] = -1e9
        response = await server.healthz(None)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(json.loads(response.body)["status"], "wedged")


class PoolTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancelled_borrower_discards_its_context(self) -> None:
        manager = browser.BrowserManager(max_concurrent=1)
        manager._browser = MagicMock()
        ctx = MagicMock(pages=[], close=AsyncMock())
        manager._new_context = AsyncMock(return_value=ctx)

        async def borrow() -> None:
            async with manager.context():
                await asyncio.Event().wait()

        task = asyncio.create_task(borrow())
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertNotIn(ctx, manager._pool)
        self.assertNotIn(ctx, manager._in_use)
        ctx.close.assert_awaited_once()

    async def test_cancel_while_waiting_for_the_pool_lock_frees_the_slot(self) -> None:
        manager = browser.BrowserManager(max_concurrent=1)
        manager._browser = MagicMock()
        ctx = MagicMock(pages=[], close=AsyncMock())
        manager._new_context = AsyncMock(return_value=ctx)
        borrowed = await manager.get_context()

        await manager._condition.acquire()  # another task holds the pool lock
        try:
            task = asyncio.create_task(manager.release_context(borrowed))
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        finally:
            manager._condition.release()
        self.assertNotIn(ctx, manager._in_use)
        self.assertIn(ctx, manager._pool)

    async def test_context_whose_page_will_not_close_is_not_reused(self) -> None:
        async def never() -> None:
            await asyncio.Event().wait()

        manager = browser.BrowserManager(max_concurrent=1)
        manager._browser = MagicMock()
        wedged = MagicMock(close=AsyncMock())
        wedged.new_page = AsyncMock(return_value=MagicMock(close=never, goto=AsyncMock()))
        wedged.pages = []
        fresh = MagicMock(pages=[], close=AsyncMock())
        manager._new_context = AsyncMock(side_effect=[wedged, fresh])

        async def parse(_page, _response):
            return "ok"

        with (
            patch.object(browser, "_CLEANUP_TIMEOUT_S", 0.05),
            patch.object(browser, "_pace", AsyncMock()),
        ):
            async with manager.context() as ctx:
                self.assertEqual(
                    await browser.fetch_page(ctx, "https://x", parse, clear_challenge=AsyncMock(return_value=False)),
                    "ok",
                )
        wedged.close.assert_awaited_once()
        self.assertNotIn(wedged, manager._pool)
        self.assertIs(await manager.get_context(), fresh)

    async def test_hanging_page_close_is_bounded(self) -> None:
        async def never() -> None:
            await asyncio.Event().wait()

        page = MagicMock(close=never)
        with patch.object(browser, "_CLEANUP_TIMEOUT_S", 0.05):
            await asyncio.wait_for(browser._close_quietly(page, "page"), 1)

    async def test_release_with_hanging_page_close_never_pools(self) -> None:
        async def never() -> None:
            await asyncio.Event().wait()

        manager = browser.BrowserManager(max_concurrent=1)
        manager._browser = MagicMock()
        page = MagicMock(close=never)
        wedged = MagicMock(pages=[page], close=AsyncMock())
        fresh = MagicMock(pages=[], close=AsyncMock())
        manager._new_context = AsyncMock(side_effect=[wedged, fresh])

        borrowed = await manager.get_context()
        self.assertIs(borrowed, wedged)
        with patch.object(browser, "_CLEANUP_TIMEOUT_S", 0.2):
            release = asyncio.create_task(manager.release_context(borrowed))
            # The slot is freed before cleanup, so a waiter does not block —
            # but it must get a fresh context, never the wedged one mid-close.
            other = await manager.get_context()
            self.assertIs(other, fresh)
            await release
        self.assertNotIn(wedged, manager._pool)


if __name__ == "__main__":
    unittest.main()
