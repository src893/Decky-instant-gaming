class ProviderUnavailableError(Exception):
    """The upstream source cannot answer right now; callers retry later."""


class StorageError(ProviderUnavailableError):
    """The local database failed; treated like an unavailable provider."""
