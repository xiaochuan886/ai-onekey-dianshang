"""HTTP client for the OneKey backend API."""

import os
from pathlib import Path
import httpx


class OneKeyClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None):
        self.base_url = (base_url or os.environ.get("ONEKEY_URL", "http://localhost:8000")).rstrip("/")
        self.api_key = api_key or os.environ.get("ONEKEY_API_KEY", "local-dev-key")

    def _headers(self) -> dict:
        return {"X-API-Key": self.api_key}

    def _get(self, path: str) -> dict:
        r = httpx.get(f"{self.base_url}{path}", headers=self._headers(), timeout=30)
        r.raise_for_status()
        return r.json()

    def _post(self, path: str, json_data: dict | None = None) -> dict:
        r = httpx.post(f"{self.base_url}{path}", headers=self._headers(), json=json_data, timeout=30)
        r.raise_for_status()
        return r.json()

    def _patch(self, path: str, json_data: dict) -> dict:
        r = httpx.patch(f"{self.base_url}{path}", headers=self._headers(), json=json_data, timeout=30)
        r.raise_for_status()
        return r.json()

    def _delete(self, path: str):
        r = httpx.delete(f"{self.base_url}{path}", headers=self._headers(), timeout=30)
        r.raise_for_status()

    def list_tasks(self, status: str | None = None) -> list[dict]:
        path = "/api/tasks"
        if status:
            path += f"?status={status}"
        return self._get(path)

    def get_task(self, task_id: str) -> dict:
        return self._get(f"/api/tasks/{task_id}")

    def create_task(self, **kwargs) -> dict:
        return self._post("/api/tasks", kwargs)

    def batch_create(self, tasks: list[dict]) -> list[dict]:
        return self._post("/api/tasks/batch", {"tasks": tasks})

    def update_task(self, task_id: str, **kwargs) -> dict:
        return self._patch(f"/api/tasks/{task_id}", kwargs)

    def delete_task(self, task_id: str):
        self._delete(f"/api/tasks/{task_id}")

    def enqueue(self, task_id: str) -> dict:
        return self._post(f"/api/tasks/{task_id}/enqueue")

    def enqueue_all(self) -> list[dict]:
        return self._post("/api/tasks/enqueue-all")

    def retry(self, task_id: str) -> dict:
        return self._post(f"/api/tasks/{task_id}/retry")

    def queue_stats(self) -> dict:
        return self._get("/api/tasks/stats/queue")

    def upload_image(self, task_id: str, file_path: str) -> dict:
        p = Path(file_path)
        mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(
            p.suffix.lower(), "image/jpeg"
        )
        with open(p, "rb") as f:
            r = httpx.post(
                f"{self.base_url}/api/files/{task_id}/upload",
                files={"file": (p.name, f, mime)},
                timeout=60,
            )
        r.raise_for_status()
        return r.json()

    def list_assets(self, task_id: str) -> list[dict]:
        return self._get(f"/api/files/{task_id}/assets")

    def download_asset(self, task_id: str, asset_id: int, out_path: str) -> str:
        r = httpx.get(
            f"{self.base_url}/api/files/{task_id}/assets/{asset_id}",
            timeout=120,
            follow_redirects=True,
        )
        r.raise_for_status()
        if "application/json" in r.headers.get("content-type", ""):
            return r.json().get("remote_url", "")
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_bytes(r.content)
        return str(Path(out_path).resolve())
