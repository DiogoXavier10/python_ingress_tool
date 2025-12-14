from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Callable, Iterable, Type, TypeVar

from .errors import IngressError

T = TypeVar("T")


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 5
    base_delay_s: float = 0.5
    max_delay_s: float = 10.0
    jitter: float = 0.2  # +/- 20%


def _backoff_delay(attempt: int, policy: RetryPolicy) -> float:
    delay = min(policy.base_delay_s * (2 ** (attempt - 1)), policy.max_delay_s)
    jitter = delay * policy.jitter
    return max(0.0, delay + random.uniform(-jitter, jitter))


def retry(
    fn: Callable[[], T],
    *,
    retry_on: Iterable[Type[BaseException]],
    policy: RetryPolicy,
    on_retry: Callable[[int, BaseException, float], None] | None = None,
) -> T:
    attempt = 1
    while True:
        try:
            return fn()
        except tuple(retry_on) as exc:
            if attempt >= policy.max_attempts:
                raise
            delay = _backoff_delay(attempt, policy)
            if on_retry:
                on_retry(attempt, exc, delay)
            time.sleep(delay)
            attempt += 1
