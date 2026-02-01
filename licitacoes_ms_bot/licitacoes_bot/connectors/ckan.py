from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

log = logging.getLogger(__name__)

@dataclass(frozen=True)
class CKANClient:
    base_url: str  # ex.: https://www.dados.ms.gov.br
    timeout_s: int = 30

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def action(self, name: str, **params: Any) -> Dict[str, Any]:
        url = f"{self.base_url.rstrip('/')}/api/3/action/{name}"
        r = requests.get(url, params=params, timeout=self.timeout_s)
        r.raise_for_status()
        return r.json()

    def package_search(self, q: str, rows: int = 10, start: int = 0) -> Dict[str, Any]:
        return self.action("package_search", q=q, rows=rows, start=start)

    def datastore_search(self, resource_id: str, q: Optional[str] = None, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        params: Dict[str, Any] = {"resource_id": resource_id, "limit": limit, "offset": offset}
        if q:
            params["q"] = q
        return self.action("datastore_search", **params)
