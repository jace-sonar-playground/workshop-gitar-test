"""Boxoffice: the ticketing API behind a small venue's website."""
import os
import secrets
from collections.abc import Callable
from datetime import datetime, timezone

from flask import Flask, request
from flask_wtf import CSRFProtect
from flask_wtf.csrf import CSRFError

from boxoffice import catalog
from boxoffice.api import checkin, events, orders, tickets
from boxoffice.errors import BoxofficeError
from boxoffice.models import Store
from boxoffice.payments import FakePayments


class CookieCSRFProtect(CSRFProtect):
    """CSRF protection for requests that are not bearer-authenticated.

    Browsers never attach an ``Authorization: Bearer`` header cross-site on their own, so a request
    carrying one cannot be forged and skips the token check even when unrelated cookies (analytics,
    consent, load balancer) ride along. Every other request with cookies gets the standard check.
    """

    def protect(self):
        if request.headers.get("Authorization", "").startswith("Bearer "):
            return
        if request.cookies:
            super().protect()


def create_app(clock: Callable[[], datetime] | None = None) -> Flask:
    app = Flask(__name__)
    # Flask ships SECRET_KEY=None by default; flask-wtf needs a key to validate CSRF tokens.
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = os.environ.get("BOXOFFICE_SECRET_KEY") or secrets.token_hex(32)
    csrf = CookieCSRFProtect()
    csrf.init_app(app)

    app.config["CLOCK"] = clock or (lambda: datetime.now(timezone.utc))
    store = Store()
    catalog.seed(store)
    app.extensions["boxoffice.store"] = store
    app.extensions["boxoffice.payments"] = FakePayments()

    for module in (events, orders, tickets, checkin):
        app.register_blueprint(module.bp)

    @app.errorhandler(BoxofficeError)
    def refuse(err: BoxofficeError):
        return {"error": err.message}, err.status

    @app.errorhandler(CSRFError)
    def refuse_csrf(err: CSRFError):
        return {"error": err.description}, 400

    return app
