"""Errors the API turns into HTTP responses."""


class UnknownPnr(Exception):
    """The booking reference is not in the data source. The API answers 404."""


class BadRequest(ValueError):
    """The request is invalid. The message is a full sentence a visitor can read. The API answers 422."""
