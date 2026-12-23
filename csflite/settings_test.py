"""Test-only settings (plan phase4-web-interface, decision 23).

The key comes from `CSFLITE_SECRET_KEY` when it is set. Otherwise a random key is made each time these
settings load. No file holds a key value.
"""

import os
import secrets

from csflite.settings import *  # noqa: F403

SECRET_KEY = os.environ.get("CSFLITE_SECRET_KEY") or secrets.token_urlsafe(50)
