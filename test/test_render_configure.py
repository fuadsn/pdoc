import pdoc
import pdoc.render


def test_configure_template_directory_together_with_math(tmp_path, monkeypatch):
    env = pdoc.render.env
    monkeypatch.setattr(env, "loader", env.loader)
    monkeypatch.setattr(env, "globals", env.globals.copy())
    monkeypatch.setitem(env.filters, "test_uppercase", str.upper)

    (tmp_path / "module.html.jinja2").write_text(
        '{% extends "default/module.html.jinja2" %}'
        '{% block nav_title %}<p>{{ "custom template" | test_uppercase }}</p>{% endblock %}',
        encoding="utf8",
    )
    module = tmp_path / "configure_render_example.py"
    module.write_text('"""Configuration example."""\n', encoding="utf8")

    pdoc.render.configure(template_directory=tmp_path)
    pdoc.render.configure(math=True)
    assert "<p>CUSTOM TEMPLATE</p>" not in pdoc.pdoc(module)

    pdoc.render.configure(template_directory=tmp_path, math=True)
    html = pdoc.pdoc(module)
    assert "<p>CUSTOM TEMPLATE</p>" in html
    assert "tex-mml-chtml.js" in html
