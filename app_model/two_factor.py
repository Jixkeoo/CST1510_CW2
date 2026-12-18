"""
two_factor.py - one-time login codes (the second step after the password).

pyotp makes a 6-digit code from a random secret and the current time (TOTP, RFC 6238).
The secret stays on the server; only the code is emailed.
"""

import pyotp


class OneTimeCode:
    """One login attempt: a random secret, the code made from it, and the check of a typed code."""

    STEP_SECONDS = 60         # pyotp makes a new code every 60 seconds (it allows at most 120)
    VALID_MINUTES = 5         # but a code is still accepted for about 5 minutes (see verify)
    MAX_TRIES = 5             # after 5 wrong codes the user must start again with the password

    def __init__(self, secret):
        self.totp = pyotp.TOTP(secret, interval=self.STEP_SECONDS)

    @staticmethod
    def new_secret():
        """A new random secret (base32 text). A new one is made for every login."""
        return pyotp.random_base32()

    def current(self, for_time=None):
        """The 6-digit code for now (or for a given time, used by the tests)."""
        return self.totp.at(for_time) if for_time is not None else self.totp.now()

    def verify(self, typed_code, for_time=None):
        """True if the typed code is right. valid_window=4 also accepts the codes of the 4 previous
        60-second steps, so an emailed code keeps working for about 5 minutes."""
        typed_code = typed_code.strip()
        if len(typed_code) != 6 or not typed_code.isdigit():
            return False
        return self.totp.verify(typed_code, for_time=for_time, valid_window=self.VALID_MINUTES - 1)