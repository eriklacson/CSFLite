"""`/static/` needs no login in public mode, so the login page can load its stylesheet (INV-17, CHK-0013 F-1)."""

STYLESHEET = "/static/assessments/styles.css"


def test_the_stylesheet_loads_without_a_session_in_public_mode(public_mode, https_client):
    r = https_client.get(STYLESHEET)

    assert r.status_code == 200
    assert r["Content-Type"].startswith("text/css")


def test_pages_still_need_the_login_in_public_mode(public_mode, https_client):
    r = https_client.get("/assessments/new")

    assert r.status_code == 302
    assert r["Location"] == "/login"


def test_a_missing_static_file_does_not_bypass_the_login(public_mode, https_client):
    r = https_client.get("/static/assessments/nope.css")

    assert r.status_code == 302
    assert r["Location"] == "/login"
