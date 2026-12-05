import json
import math
import warnings
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


PROJECT_ROOT = Path(__file__).resolve().parent.parent
USAGE_FILE = PROJECT_ROOT / "outputs" / "usage.jsonl"
PRICING_FILE = PROJECT_ROOT / "config" / "pricing.json"

VALID_STATUSES = {
    "success",
    "error",
    "empty_response",
    "dry_run",
}


def _validate_amount(value):
    """Usage amounts must be finite, non-negative numbers."""
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(
            "Usage amounts must be non-negative finite numbers."
        )


def estimate_token_cost(provider, model, usage):
    """Estimate standard text-token costs from a dated pricing file.

    If cached input is not reported, estimate all input at the
    uncached rate. Unsupported models and pricing remain unknown.
    """
    try:
        prices = json.loads(PRICING_FILE.read_text(encoding="utf-8"))
        rate = prices.get(provider, {}).get(model)

        if not rate:
            return None

        if (
            rate["currency"] != "USD"
            or rate["unit"] != "1000000_tokens"
            or rate["service_tier"] != "standard"
        ):
            return None

        source = rate["source"]
        checked = rate["checked_date"]

        if not source or not checked:
            return None

        datetime.strptime(checked, "%Y-%m-%d")

        input_tokens = usage.get("input_tokens")
        output_tokens = usage.get("output_tokens")

        if input_tokens is None or output_tokens is None:
            return None

        _validate_amount(input_tokens)
        _validate_amount(output_tokens)

        # Higher-context rates need separate handling.
        if provider == "openai" and input_tokens > 272_000:
            return None

        input_rate = rate["input"]
        output_rate = rate["output"]
        _validate_amount(input_rate)
        _validate_amount(output_rate)

        input_cost = input_tokens * input_rate

        cached = usage.get("cached_input_tokens")
        if cached is not None:
            _validate_amount(cached)

            if cached > input_tokens:
                return None

            cached_rate = rate["cached_input"]
            _validate_amount(cached_rate)

            input_cost = (
                (input_tokens - cached) * input_rate
                + cached * cached_rate
            )

        cost = (
            input_cost + output_tokens * output_rate
        ) / 1_000_000

        return {
            "estimated_cost_usd": cost,
            "pricing_source": source,
            "pricing_checked_date": checked,
        }

    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def record_usage(
    *,
    provider,
    task,
    requested_model=None,
    actual_model=None,
    operation_id=None,
    response_id=None,
    status="success",
    api_called=True,
    fallback=False,
    reported_usage=None,
    submitted_usage=None,
    estimated_usage=None,
    estimated_cost_usd=None,
    pricing_source=None,
    pricing_checked_date=None,
    error_type=None,
):
    """Save one application-level provider attempt.

    Usage examples:
        {"input_tokens": 150, "output_tokens": 80}
        {"characters": 56}
        {"audio_seconds": 10, "credits": 100}

    Reported, submitted and estimated quantities remain separate.
    Missing usage is unknown, not zero.

    Never pass prompts, content, API keys or personal data.
    Automatic token pricing assumes ordinary Standard processing.
    Other pricing arrangements must be handled by the integration.
    """
    if status not in VALID_STATUSES:
        raise ValueError(f"Unknown usage status: {status}")

    if not isinstance(api_called, bool):
        raise ValueError("api_called must be a boolean.")

    if status == "dry_run" and api_called:
        raise ValueError("A dry run cannot have api_called=True.")

    usage_groups = {
        "reported_usage": dict(reported_usage or {}),
        "submitted_usage": dict(submitted_usage or {}),
        "estimated_usage": dict(estimated_usage or {}),
    }

    for group in usage_groups.values():
        for unit, amount in group.items():
            if not isinstance(unit, str) or not unit.strip():
                raise ValueError("Usage units must have non-empty names.")
            _validate_amount(amount)

    # Use only an actual known model for automatic pricing.
    if (
        estimated_cost_usd is None
        and api_called
        and status in {"success", "empty_response"}
        and actual_model
    ):
        estimate = estimate_token_cost(
            provider,
            actual_model,
            usage_groups["reported_usage"],
        )

        if estimate is not None:
            estimated_cost_usd = estimate["estimated_cost_usd"]
            pricing_source = estimate["pricing_source"]
            pricing_checked_date = estimate["pricing_checked_date"]

    if estimated_cost_usd is not None:
        _validate_amount(estimated_cost_usd)

        if not api_called:
            raise ValueError(
                "Do not record an incurred cost for a dry run."
            )

        if not pricing_source or not pricing_checked_date:
            raise ValueError(
                "A cost estimate requires a pricing source and checked date."
            )

        datetime.strptime(pricing_checked_date, "%Y-%m-%d")

    record = {
        "schema_version": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "record_id": uuid4().hex,
        "operation_id": operation_id,
        "provider": provider,
        "task": task,
        "requested_model": requested_model,
        "actual_model": actual_model,
        "response_id": response_id,
        "status": status,
        "api_called": api_called,
        "fallback": fallback,
        **usage_groups,
        "estimated_cost_usd": estimated_cost_usd,
        "cost_status": (
            "not_applicable"
            if not api_called
            else "estimated"
            if estimated_cost_usd is not None
            else "unknown"
        ),
        "pricing_source": pricing_source,
        "pricing_checked_date": pricing_checked_date,
        # Class/category only: never a raw error message.
        "error_type": error_type,
    }

    line = json.dumps(record, ensure_ascii=False, allow_nan=False)

    try:
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with USAGE_FILE.open("a", encoding="utf-8") as file:
            file.write(line + "\n")
    except OSError:
        warnings.warn(
            "Usage could not be saved; this attempt is missing from the log.",
            RuntimeWarning,
            stacklevel=2,
        )

    return record


def _validate_record(row):
    """Validate a complete record before adding any values to totals."""
    if not isinstance(row, dict) or row.get("schema_version") != 1:
        raise ValueError("Unsupported usage record.")

    if not isinstance(row["provider"], str) or not row["provider"]:
        raise ValueError("Invalid provider.")

    for field in ("actual_model", "requested_model"):
        if row.get(field) is not None and not isinstance(row[field], str):
            raise ValueError("Invalid model.")

    if not isinstance(row["api_called"], bool):
        raise ValueError("Invalid api_called.")

    if row["status"] not in VALID_STATUSES:
        raise ValueError("Invalid status.")

    if row["status"] == "dry_run" and row["api_called"]:
        raise ValueError("Invalid dry run.")

    for field in (
        "reported_usage",
        "submitted_usage",
        "estimated_usage",
    ):
        if not isinstance(row[field], dict):
            raise ValueError("Invalid usage group.")

        for unit, amount in row[field].items():
            if not isinstance(unit, str) or not unit.strip():
                raise ValueError("Invalid usage unit.")
            _validate_amount(amount)

    cost = row["estimated_cost_usd"]
    if cost is not None:
        _validate_amount(cost)
        if not row["api_called"]:
            raise ValueError("Non-API record cannot have incurred cost.")


def usage_summary():
    """Summarise records per provider and model.

    Historical unknown costs are not recalculated with today's prices.
    Malformed records are counted and skipped without partial totals.
    """
    groups = {}
    unreadable_records = 0

    if not USAGE_FILE.exists():
        return {
            "groups": [],
            "unreadable_records": 0,
        }

    with USAGE_FILE.open(encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            try:
                row = json.loads(line)
                _validate_record(row)
            except (ValueError, KeyError, TypeError, AttributeError):
                unreadable_records += 1
                continue

            provider = row["provider"]
            model = row.get("actual_model") or row.get("requested_model")
            key = (provider, model)

            group = groups.setdefault(
                key,
                {
                    "provider": provider,
                    "model": model,
                    "recorded_attempts": 0,
                    "api_attempts": 0,
                    "dry_runs": 0,
                    "non_api_attempts": 0,
                    "error_attempts": 0,
                    "attempts_without_reported_usage": 0,
                    "reported_usage": {},
                    "submitted_usage": {},
                    "estimated_usage": {},
                    "known_estimated_cost_usd": 0.0,
                    "attempts_with_unknown_cost": 0,
                },
            )

            group["recorded_attempts"] += 1

            if not row["api_called"]:
                group["non_api_attempts"] += 1
                if row["status"] == "dry_run":
                    group["dry_runs"] += 1
                continue

            group["api_attempts"] += 1

            if row["status"] in {"error", "empty_response"}:
                group["error_attempts"] += 1

            if not row["reported_usage"]:
                group["attempts_without_reported_usage"] += 1

            for field in (
                "reported_usage",
                "submitted_usage",
                "estimated_usage",
            ):
                for unit, amount in row[field].items():
                    totals = group[field]
                    totals[unit] = totals.get(unit, 0) + amount

            cost = row["estimated_cost_usd"]

            if cost is None:
                group["attempts_with_unknown_cost"] += 1
            else:
                group["known_estimated_cost_usd"] += cost

    results = []

    for group in groups.values():
        group["total_estimated_cost_usd"] = (
            None
            if group["attempts_with_unknown_cost"]
            else group["known_estimated_cost_usd"]
        )
        results.append(group)

    return {
        "groups": results,
        "unreadable_records": unreadable_records,
    }