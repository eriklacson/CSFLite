"""Test-only settings (plan phase4-web-interface, decision 23).

The key comes from `CSFLITE_SECRET_KEY` when it is set. Otherwise a random key is made each time these
settings load, before the production settings check for it. No file holds a key value.
"""

import os
import secrets

if not os.environ.get("CSFLITE_SECRET_KEY", "").strip():
    os.environ["CSFLITE_SECRET_KEY"] = secrets.token_urlsafe(50)

from csflite.settings import *  # noqa: E402, F403

SECRET_KEY = os.environ["CSFLITE_SECRET_KEY"]

# Tests run without `collectstatic`, so WhiteNoise reads static files through Django's finders.
WHITENOISE_USE_FINDERS = True
