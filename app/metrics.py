"""Метрики производительности"""
from collections import defaultdict, deque
from typing import Dict, Any


class Metrics:
    """Сбор метрик производительности"""
    def __init__(self):
        self.request_count = 0
        self.error_count = 0
        self.total_response_time = 0.0
        self.request_times: deque = deque(maxlen=1000)
        self.endpoint_stats: Dict[str, Dict] = defaultdict(lambda: {"count": 0, "errors": 0, "total_time": 0.0})
    
    def record_request(self, endpoint: str, response_time: float, is_error: bool = False):
        self.request_count += 1
        self.total_response_time += response_time
        self.request_times.append(response_time)
        self.endpoint_stats[endpoint]["count"] += 1
        self.endpoint_stats[endpoint]["total_time"] += response_time
        if is_error:
            self.error_count += 1
            self.endpoint_stats[endpoint]["errors"] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        avg_response_time = (
            self.total_response_time / self.request_count
            if self.request_count > 0 else 0.0
        )
        return {
            "total_requests": self.request_count,
            "total_errors": self.error_count,
            "average_response_time_ms": round(avg_response_time * 1000, 2),
            "p95_response_time_ms": round(self._percentile(95) * 1000, 2) if self.request_times else 0,
            "p99_response_time_ms": round(self._percentile(99) * 1000, 2) if self.request_times else 0,
            "endpoints": {
                endpoint: {
                    "count": stats["count"],
                    "errors": stats["errors"],
                    "avg_time_ms": round(stats["total_time"] / stats["count"] * 1000, 2) if stats["count"] > 0 else 0
                }
                for endpoint, stats in self.endpoint_stats.items()
            }
        }
    
    def _percentile(self, percentile: int) -> float:
        if not self.request_times:
            return 0.0
        sorted_times = sorted(self.request_times)
        index = int(len(sorted_times) * percentile / 100)
        return sorted_times[min(index, len(sorted_times) - 1)]

