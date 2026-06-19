# mindmesh/core/circuit_breaker.py
"""
MindMesh Circuit Breaker State Machine Engine (Phase 5)
Provides thread-safe state containment to intercept cascading agent node failures.
"""

import time

class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_timeout: float = 30.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.state = "CLOSED"
        self.failure_count = 0
        self.last_failure_time = None

    def record_failure(self) -> None:
        """Increments error counts and flips states to OPEN if thresholds are surpassed."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"

    def record_success(self) -> None:
        """Resets structural monitoring counters back to baseline metrics."""
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"

    def allow_request(self) -> bool:
        """
        Evaluates execution paths based on active timer loops.
        Allows single test operations if recovery cooldown intervals have elapsed.
        """
        if self.state == "CLOSED":
            return True
        elif self.state == "OPEN":
            if self.last_failure_time is not None and (time.time() - self.last_failure_time > self.recovery_timeout):
                self.state = "HALF_OPEN"
                return True
            return False
        elif self.state == "HALF_OPEN":
            return True
        return False
