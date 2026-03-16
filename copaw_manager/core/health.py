# -*- coding: utf-8 -*-
"""Health check for CoPaw service."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

import requests


@dataclass
class HealthResult:
    ok: bool
    status_code: Optional[int]
    response_ms: float
    version: Optional[str]
    message: str


def check_health(host: str, port: int, timeout: float = 5.0) -> HealthResult:
    url = f"http://{host}:{port}/api/version"
    t0 = time.perf_counter()
    try:
        resp = requests.get(url, timeout=timeout)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        if resp.status_code == 200:
            data = resp.json()
            version = data.get("version", "unknown")
            return HealthResult(
                ok=True,
                status_code=200,
                response_ms=elapsed_ms,
                version=version,
                message=f"服务健康 · 版本 {version} · 响应 {elapsed_ms:.0f}ms",
            )
        else:
            return HealthResult(
                ok=False,
                status_code=resp.status_code,
                response_ms=(time.perf_counter() - t0) * 1000,
                version=None,
                message=f"服务异常 · HTTP {resp.status_code}",
            )
    except requests.exceptions.ConnectionError:
        elapsed_ms = (time.perf_counter() - t0) * 1000
        return HealthResult(
            ok=False,
            status_code=None,
            response_ms=elapsed_ms,
            version=None,
            message="连接失败 · 服务未运行或端口未开放",
        )
    except requests.exceptions.Timeout:
        elapsed_ms = (time.perf_counter() - t0) * 1000
        return HealthResult(
            ok=False,
            status_code=None,
            response_ms=elapsed_ms,
            version=None,
            message=f"请求超时 · {timeout:.0f}s 无响应",
        )
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - t0) * 1000
        return HealthResult(
            ok=False,
            status_code=None,
            response_ms=elapsed_ms,
            version=None,
            message=f"检测错误 · {exc}",
        )
