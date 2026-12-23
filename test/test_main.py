from pathlib import Path
from unittest.mock import call
from unittest.mock import patch
import warnings

import pytest

from pdoc import pdoc
from pdoc import render
from pdoc.__main__ import _nicer_showwarning
from pdoc.__main__ import cli

here = Path(__file__).parent


def test_cli(capsys, tmp_path):
    cli([str(here / "testdata" / "demo_long.py"), "-o", str(tmp_path)])
    assert (tmp_path / "demo_long.html").read_text().startswith("<!doctype html>")
    assert (tmp_path / "index.html").read_text().startswith("<!doctype html>")

    with pytest.raises(SystemExit, match="1"):
        cli([])
    assert capsys.readouterr().out.startswith("usage:")


def test_cli_version(capsys):
    cli(["--version"])
    assert "pdoc:" in capsys.readouterr().out


def test_cli_web(capsys):
    with patch("pdoc.web.open_browser") as open_browser:
        with patch(
            "pdoc.web.DocServer.serve_forever", side_effect=KeyboardInterrupt
        ) as serve_forever:
            cli([str(here / "testdata" / "demopackage" / "_child_d.py")])
    assert open_browser.call_args[0][0].startswith("http://localhost")
    assert serve_forever.call_args == call()
    assert capsys.readouterr().out.startswith("pdoc server ready")


def test_cli_web_port_used(capsys):
    with patch("pdoc.web.DocServer", side_effect=OSError):
        with pytest.raises(SystemExit, match="1"):
            cli(["dataclasses"])
    assert "Cannot start web server" in capsys.readouterr().out


def test_api(tmp_path):
    assert pdoc(here / "testdata" / "demo_long.py").startswith("<!doctype html>")

    with pytest.raises(ValueError, match="No modules found matching spec"):
        with pytest.warns(UserWarning, match="Cannot find spec"):
            pdoc(here / "notfound.py")

    with pytest.raises(RuntimeError, match="Error importing"):
        pdoc(here / "testdata" / "import_err_simple.py")

    # temporarily insert syntax error - we don't leave it permanently to not confuse mypy, flake8 and black.
    f = here / "syntax_err" / "syntax_err.py"
    f.write_bytes(b"class")
    try:
        with pytest.raises(RuntimeError, match="Error importing"):
            pdoc(here / "syntax_err", output_directory=tmp_path)
    finally:
        f.write_bytes(b"# syntax error will be inserted by test here\n")


def test_configure_replaces_options(tmp_path, monkeypatch):
    module = tmp_path / "reset_example.py"
    module.write_text('"""foo bar baz"""\n', encoding="utf8")
    templates = tmp_path / "templates"
    templates.mkdir()
    (templates / "module.html.jinja2").write_text(
        '{% extends "default/module.html.jinja2" %}\n'
        "{% macro docstring(var) %}\n"
        "{{ var.docstring | to_markdown | rewrite | to_html | linkify(namespace=var.qualname) }}\n"
        "{% endmacro %}\n",
        encoding="utf8",
    )
    monkeypatch.setitem(
        render.env.filters, "rewrite", lambda s: s.replace("foo", "FoO")
    )
    try:
        render.configure(template_directory=templates)
        html = pdoc(module)
        assert "FoO bar baz" in html
        assert 'id="MathJax-script"' not in html

        render.configure(math=True)
        html = pdoc(module)
        assert "foo bar baz" in html
        assert "FoO bar baz" not in html
        assert 'id="MathJax-script"' in html

        render.configure(template_directory=templates, math=True)
        html = pdoc(module)
        assert "FoO bar baz" in html
        assert 'id="MathJax-script"' in html
    finally:
        render.configure()


def test_patch_showwarnings(capsys, monkeypatch):
    monkeypatch.setattr(warnings, "showwarning", _nicer_showwarning)

    warnings.warn("test")
    assert capsys.readouterr().err.startswith("Warn: test (")

    warnings.warn("test", RuntimeWarning)
    assert capsys.readouterr().err == "Warn: test\n"

    warnings.warn("test", SyntaxWarning)
    assert capsys.readouterr().err.startswith("SyntaxWarning: test (")
