"""Response time and concurrency of an isolated, seeded copy. Usage: measure_performance.py STACK_JSON OUT_JSON

STACK_JSON holds {"api": url, "password": demo password} for a throwaway stack. Requests are sent from the
same PC, so network time is close to zero: these are server response times, not page loads over the internet.
"""
import asyncio
import json
import statistics
import sys
import time

import httpx

cfg = json.load(open(sys.argv[1]))
USERS = {"business": "demo.agri@example.com", "investor": "demo.investor1@example.com", "admin": "demo.admin@example.com"}
CASES = [("GET /api/health", None, "/api/health"),
         ("GET /api/businesses/me", "business", "/api/businesses/me"),
         ("GET /api/verification/status", "business", "/api/verification/status"),
         ("GET /api/businesses/{id}/analytics", "investor", "/api/businesses/1/analytics"),
         ("GET /api/businesses/{id}", "investor", "/api/businesses/1"),
         ("GET /api/recommendations", "investor", "/api/recommendations"),
         ("GET /api/search", "investor", "/api/search"),
         ("GET /api/notifications", "investor", "/api/notifications"),
         ("GET /api/admin/verifications", "admin", "/api/admin/verifications"),
         ("GET /api/admin/analytics", "admin", "/api/admin/analytics")]


def pct(values, p):
    s = sorted(values)
    return s[min(len(s) - 1, max(0, round(p / 100 * len(s) + 0.5) - 1))]


def summary(times, errors, wall):
    ms = [t * 1000 for t in times]
    return {"requests": len(ms), "errors": errors, "mean_ms": round(statistics.fmean(ms), 1), "median_ms": round(statistics.median(ms), 1),
            "p95_ms": round(pct(ms, 95), 1), "max_ms": round(max(ms), 1), "requests_per_second": round(len(ms) / wall, 1)}


async def run(client, path, total, concurrency):
    times, errors = [], 0
    gate = asyncio.Semaphore(concurrency)

    async def one():
        nonlocal errors
        async with gate:
            t = time.perf_counter()
            try:
                ok = (await client.get(path)).status_code == 200
            except httpx.HTTPError:
                ok = False
            times.append(time.perf_counter() - t)
            errors += not ok

    started = time.perf_counter()
    await asyncio.gather(*(one() for _ in range(total)))
    return summary(times, errors, time.perf_counter() - started)


async def main():
    clients = {None: httpx.AsyncClient(base_url=cfg["api"], timeout=60)}
    logins = {}
    for role, email in USERS.items():
        c = httpx.AsyncClient(base_url=cfg["api"], timeout=60)
        t = time.perf_counter()
        r = await c.post("/api/auth/login", json={"email": email, "password": cfg["password"]})
        r.raise_for_status()
        logins[role] = round((time.perf_counter() - t) * 1000, 1)
        token = r.json().get("access_token")
        if token:
            c.headers["Authorization"] = f"Bearer {token}"
        clients[role] = c
    out = {"login_ms": logins, "sequential_50": {}, "concurrent": {}}
    for name, role, path in CASES:
        await run(clients[role], path, 3, 1)  # warm-up, not counted
        out["sequential_50"][name] = await run(clients[role], path, 50, 1)
        print(name, out["sequential_50"][name], flush=True)
    for name, role, path in (CASES[5], CASES[6]):
        for users in (10, 50, 100):
            key = f"{name} x{users}"
            out["concurrent"][key] = await run(clients[role], path, users * 3, users)
            print(key, out["concurrent"][key], flush=True)
    for c in clients.values():
        await c.aclose()
    json.dump(out, open(sys.argv[2], "w"), indent=2)


asyncio.run(main())
