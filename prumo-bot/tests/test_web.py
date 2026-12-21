"""A versão web do app é servida pelo mesmo servidor, sem atrapalhar as rotas do bot."""
from fastapi.testclient import TestClient

from prumo.app import criar_app


def test_serve_app_web_e_mantem_rotas(ctx, tmp_path):
    (tmp_path / "index.html").write_text("<html>app</html>")
    (tmp_path / "_expo").mkdir()
    (tmp_path / "_expo" / "x.js").write_text("js")
    (tmp_path.parent / "segredo.txt").write_text("nao")
    ctx.cfg.web_dir = str(tmp_path)
    c = TestClient(criar_app(ctx.bot, ctx.cfg, agendar=False))

    assert c.get("/").text == "<html>app</html>"
    assert c.get("/hoje").text == "<html>app</html>"  # rota do app cai no index
    assert c.get("/_expo/x.js").text == "js"
    assert c.get("/saude").json() == {"ok": True}
    assert c.get("/app/v1/plano").status_code == 401  # API continua respondendo
    assert c.get("/app/v1/nao-existe").status_code == 404
    assert "nao" not in c.get("/../segredo.txt").text
    assert "nao" not in c.get("/%2e%2e/segredo.txt").text
