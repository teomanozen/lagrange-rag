"""Counts the tokens and the estimated cost of every API call, grouped by pipeline step."""

from litellm import cost_per_token

calls = []


def track(step, model, response):
    """Remember what one API call used. Call it right after the response arrives."""
    used = getattr(response, "usage", None)
    tokens_in = getattr(used, "prompt_tokens", 0) or 0
    tokens_out = getattr(used, "completion_tokens", 0) or 0  # embeddings have no output
    try:
        cost = sum(cost_per_token(model=model, prompt_tokens=tokens_in, completion_tokens=tokens_out))
    except Exception:
        # Never raise here: the callers use @retry_api, so an error would repeat a paid API call.
        cost = None
    calls.append({"step": step, "in": tokens_in, "out": tokens_out, "cost": cost})


def take():
    """Return the calls recorded so far and start again from zero."""
    taken = calls[:]
    calls.clear()
    return taken


def total_cost():
    return sum(call["cost"] or 0 for call in calls)


def print_summary():
    print(f"\n{'Step':<12}{'Calls':>7}{'Tokens in':>12}{'Tokens out':>12}{'Cost ($)':>12}")
    for step in dict.fromkeys(call["step"] for call in calls):
        rows = [call for call in calls if call["step"] == step]
        tokens_in, tokens_out = sum(r["in"] for r in rows), sum(r["out"] for r in rows)
        cost = sum(r["cost"] or 0 for r in rows)
        print(f"{step:<12}{len(rows):>7}{tokens_in:>12,}{tokens_out:>12,}{cost:>12.5f}")
    print(f"{'TOTAL':<12}{len(calls):>7}{'':>24}{total_cost():>12.5f}")
    if any(call["cost"] is None for call in calls):
        print("Warning: some calls have no known price, the real cost is higher.")
