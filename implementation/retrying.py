"""One shared retry rule for all API calls: up to 5 attempts, and every error is printed."""

from tenacity import retry, stop_after_attempt, wait_exponential


def print_error(state):
    error = state.outcome.exception()
    print(
        f"\n{state.fn.__name__} failed (attempt {state.attempt_number}/5), "
        f"retrying in {state.next_action.sleep:.0f}s: {type(error).__name__}: {str(error)[:300]}"
    )


def give_up(state):
    # A plain RuntimeError on purpose: litellm errors cannot travel back from the ingest worker
    # processes, and the main process would wait forever.
    error = state.outcome.exception()
    raise RuntimeError(f"{state.fn.__name__} gave up after 5 attempts: {type(error).__name__}: {error}") from error


retry_api = retry(
    wait=wait_exponential(multiplier=1, min=10, max=240),
    stop=stop_after_attempt(5),
    before_sleep=print_error,
    retry_error_callback=give_up,
)
