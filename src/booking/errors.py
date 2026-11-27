"""Domeenivead: rikutud äriregel annab alati ühe neist."""


class BookingError(Exception):
    pass


class CourtAlreadyBooked(BookingError):
    pass


class CancellationTooLate(BookingError):
    pass
