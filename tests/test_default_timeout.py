"""`default_timeout`: the Borrower Central calls that waited a fixed 30 s.

Without it every call keeps its own default (30 s here), so existing users see
no change; with it those calls use it; a timeout passed to a call always wins;
calls that already had a longer default are untouched.
"""
import asyncio

import httpx
import pytest

from altscore import AltScore, AltScoreAsync

API_KEY = "test-key"


class _Captured(Exception):
    pass


def _capture_sync(monkeypatch):
    seen = []

    def fake_send(self, request, *args, **kwargs):
        seen.append(request.extensions["timeout"]["read"])
        raise _Captured()

    monkeypatch.setattr(httpx.Client, "send", fake_send)
    return seen


def _capture_async(monkeypatch):
    seen = []

    async def fake_send(self, request, *args, **kwargs):
        seen.append(request.extensions["timeout"]["read"])
        raise _Captured()

    monkeypatch.setattr(httpx.AsyncClient, "send", fake_send)
    return seen


def _attempt(call, *args, **kwargs):
    """Each fake send records the timeout and stops the call there."""
    try:
        call(*args, **kwargs)
    except _Captured:
        return
    raise AssertionError("the call never reached httpx")


async def _attempt_async(call, *args, **kwargs):
    try:
        await call(*args, **kwargs)
    except _Captured:
        return
    raise AssertionError("the call never reached httpx")


def _calls(bc):
    _attempt(bc.borrower_fields.create, {"borrowerId": "b", "key": "k", "value": "v"})
    _attempt(bc.borrower_fields.patch, "id1", {"borrowerId": "b", "key": "k", "value": "v2"})
    _attempt(bc.borrower_fields.query, borrower_id="b")
    _attempt(bc.workflows.retrieve, "wf1")
    _attempt(bc.workflows.retrieve_by_alias_version, "a", "v1")
    _attempt(bc.api.get, "/v1/anything")


def test_without_default_timeout_calls_keep_30_seconds(monkeypatch):
    seen = _capture_sync(monkeypatch)
    _calls(AltScore(api_key=API_KEY).borrower_central)
    assert seen and all(t == 30 for t in seen), seen


def test_default_timeout_applies_to_the_30_second_calls(monkeypatch):
    seen = _capture_sync(monkeypatch)
    _calls(AltScore(api_key=API_KEY, default_timeout=90).borrower_central)
    assert seen and all(t == 90 for t in seen), seen


def test_an_explicit_timeout_always_wins(monkeypatch):
    seen = _capture_sync(monkeypatch)
    bc = AltScore(api_key=API_KEY, default_timeout=90).borrower_central
    _attempt(bc.workflows.retrieve, "wf1", timeout=5)
    _attempt(bc.borrower_fields.query, borrower_id="b", timeout=7)
    _attempt(bc.api.get, "/v1/anything", timeout=11)
    assert seen == [5, 7, 11]


def test_longer_defaults_are_not_touched(monkeypatch):
    seen = _capture_sync(monkeypatch)
    bc = AltScore(api_key=API_KEY, default_timeout=90).borrower_central
    _attempt(bc.borrowers.retrieve, "b1")  # borrowers keep their own 120 s
    assert seen == [120], seen


def test_async_client_uses_default_timeout(monkeypatch):
    seen = _capture_async(monkeypatch)

    async def run():
        bc = AltScoreAsync(api_key=API_KEY, default_timeout=90).borrower_central
        await _attempt_async(bc.borrower_fields.create, {"borrowerId": "b", "key": "k", "value": "v"})
        await _attempt_async(bc.workflows.retrieve, "wf1")
        await _attempt_async(bc.borrower_fields.query, borrower_id="b")

    asyncio.run(run())
    assert seen and all(t == 90 for t in seen), seen


def test_async_client_without_default_timeout_keeps_30(monkeypatch):
    seen = _capture_async(monkeypatch)

    async def run():
        bc = AltScoreAsync(api_key=API_KEY).borrower_central
        await _attempt_async(bc.workflows.retrieve, "wf1")

    asyncio.run(run())
    assert seen == [30]
