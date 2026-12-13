"""HTTP transport for the real FastAPI services (demo path)."""
import os
import time

import httpx

from agentguard.executor import Resp, TIMEOUT, UNSUPPORTED

URLS = {
    "order": "http://127.0.0.1:8001",
    "inventory": "http://127.0.0.1:8002",
    "payment": "http://127.0.0.1:8003",
}

# read-back endpoints and the body key that wraps the record
READ = {
    "order": ("/orders/by-key/{key}", "order", False),
    "inventory": ("/reservations/by-key/{key}", "reservation", True),
    "payment": ("/payments/by-key/{key}", "payment", False),
}


def _json(response):
    try:
        return response.json()
    except ValueError:
        return {}


class HttpTransport:
    def __init__(self, client, crash_after_step=None, sleep_cap=0.5,
                 verbose=True):
        self.client = client
        self.crash_after_step = crash_after_step
        self.sleep_cap = sleep_cap
        self.verbose = verbose
        self._start = time.monotonic()
        self._virtual_sleep = 0.0

    def _log(self, message):
        if self.verbose:
            print(message, flush=True)

    # -- Transport interface -------------------------------------------
    def send(self, step, svc, op, params, key=None):
        base = URLS[svc]
        if step == "compensate:create_order":
            url, payload = f"{base}/orders/{params['order_id']}/cancel", {}
        elif step == "compensate:reserve_inventory":
            url, payload = f"{base}/inventory/release", dict(params)
        else:
            path = {"create_order": "/orders",
                    "reserve_inventory": "/inventory/reserve",
                    "create_payment": "/payments"}[step]
            url = base + path
            payload = {"idempotency_key": key, **params}
        self._log(f"  -> POST {url.replace(base, svc)}")
        try:
            response = self.client.post(url, json=payload)
        except httpx.RequestError as error:      # response lost / timeout
            self._log(f"  <- no response ({type(error).__name__})")
            return Resp(TIMEOUT)
        self._log(f"  <- {response.status_code}")
        return Resp(response.status_code, _json(response))

    def read(self, svc, key):
        path, wrap, already_wrapped = READ[svc]
        self._log(f"  -> verify {svc} by key")
        try:
            response = self.client.get(URLS[svc] + path.format(key=key))
        except httpx.RequestError:
            return Resp(TIMEOUT)
        if response.status_code == 405:
            return Resp(UNSUPPORTED)
        if response.status_code != 200:
            return Resp(response.status_code)
        data = _json(response)
        record = data[wrap] if already_wrapped else data
        return Resp(200, {"created": False, wrap: record})

    def sleep(self, seconds):
        time.sleep(min(seconds, self.sleep_cap))
        self._virtual_sleep += seconds      # budgets count the requested wait

    def now(self):
        return (time.monotonic() - self._start) + self._virtual_sleep

    def step_done(self, step):
        if self.crash_after_step == step:
            print(f"[CRASH INJECTION] Process terminated after {step}.",
                  flush=True)
            os._exit(91)
