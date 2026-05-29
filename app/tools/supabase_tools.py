"""
Supabase read-only tools used by the Redemption advisor.
Tool names match the tool_policy declared in the API response.
"""
from __future__ import annotations
import os
from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from supabase import Client


@lru_cache(maxsize=1)
def _client() -> "Client":
    from supabase import create_client  # lazy — not needed at import time
    url = os.environ["SUPABASE_URL"]
    key = os.environ["SUPABASE_SERVICE_KEY"]
    return create_client(url, key)


def get_user_points(user_id: str) -> dict:
    """Tool: fetch points balance for a user."""
    resp = (
        _client()
        .table("user_points")
        .select("points_balance, currency")
        .eq("user_id", user_id)
        .single()
        .execute()
    )
    if not resp.data:
        raise ValueError(f"No points record found for user {user_id}")
    return resp.data  # {"points_balance": int, "currency": str}


def get_redemption_options() -> list[dict]:
    """Tool: fetch all redemption options from the catalogue."""
    resp = (
        _client()
        .table("redemption_options")
        .select("id, label, type, points_required, cash_value, availability")
        .neq("availability", "unavailable")
        .execute()
    )
    return resp.data or []
