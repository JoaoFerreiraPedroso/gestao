"""
repositories/base.py
--------------------
Classe base que encapsula toda comunicacao HTTP com o Supabase REST API.
"""

import requests
from config import SUPABASE_URL, SUPABASE_ANON_KEY


class SupabaseRepository:

    table = ""

    def __init__(self, access_token=None):
        self._token    = access_token or SUPABASE_ANON_KEY
        self._base_url = f"{SUPABASE_URL}/rest/v1/{self.table}"

    @property
    def _headers(self):
        return {
            "apikey":        SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {self._token}",
            "Content-Type":  "application/json",
            "Prefer":        "return=representation",
        }

    def find(self, filters=None, order=None):
        params = dict(filters or {})
        if order:
            params["order"] = order
        qs  = "&".join(f"{k}={v}" for k, v in params.items())
        url = f"{self._base_url}?{qs}" if qs else self._base_url
        resp = requests.get(url, headers=self._headers, timeout=10)
        self._raise_for_status(resp, "find")
        return resp.json()

    def find_one(self, filters):
        results = self.find(filters)
        return results[0] if results else None

    def insert(self, data):
        resp = requests.post(self._base_url, headers=self._headers, json=data, timeout=10)
        self._raise_for_status(resp, "insert")
        return resp.json()

    def update(self, filters, data):
        qs   = "&".join(f"{k}={v}" for k, v in filters.items())
        url  = f"{self._base_url}?{qs}"
        resp = requests.patch(url, headers=self._headers, json=data, timeout=10)
        self._raise_for_status(resp, "update")
        result = resp.json()
        return result[0] if isinstance(result, list) and result else {}

    def delete(self, filters):
        qs   = "&".join(f"{k}={v}" for k, v in filters.items())
        url  = f"{self._base_url}?{qs}"
        resp = requests.delete(url, headers=self._headers, timeout=10)
        self._raise_for_status(resp, "delete")

    @staticmethod
    def _raise_for_status(resp, operation):
        if resp.status_code >= 400:
            try:
                detalhe = resp.json().get("message") or resp.text[:300]
            except Exception:
                detalhe = resp.text[:300]
            raise RuntimeError(
                f"[Supabase] Erro HTTP {resp.status_code} em '{operation}': {detalhe}"
            )
