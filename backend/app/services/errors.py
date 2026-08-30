class InsufficientDataError(RuntimeError):
    """Raised when a report/score is requested before enough data has been
    ingested to compute it honestly. Callers should surface this to the
    user as "insufficient data", never fall back to a guess."""
