"""
Domain exceptions for the Freight Exchange system.
Team AI-048 | PS-099
"""


class FreightError(Exception):
    """Base exception for all domain errors."""


class RegistrationError(FreightError):
    """Raised when an entity cannot be registered."""


class LoadRejectedError(FreightError):
    """Raised when a load is rejected at posting time."""


class EligibilityError(FreightError):
    """Raised when no eligible trucks are found."""


class MatchingError(FreightError):
    """Raised when a matching cycle encounters an unrecoverable error."""


class BidError(FreightError):
    """Raised when a bid or counteroffer violates rules."""


class StateTransitionError(FreightError):
    """Raised when an invalid trip-state transition is attempted."""


class SettlementError(FreightError):
    """Raised when settlement computation fails."""


class DuplicateIDError(RegistrationError):
    """Raised when an entity with the same ID already exists."""


class UnknownCityPairError(LoadRejectedError):
    """Raised when the distance between two cities is not in the table."""
