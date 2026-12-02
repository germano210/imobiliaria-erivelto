"""R86 (23/11): contador do Desempenho (/api/visto e /api/painel/desempenho) e os campos novos do imóvel
(cômodos em linhas com observação, "o que tem", onde fica, preço por mês/dia/ano) passando pelo servidor."""
from conftest import cliente, imovel, publicar


def test_r86_visto_soma_site_e_imovel_sem_dado_pessoal(painel, c):
    publicar(painel, imovel("v1"))
    assert c.post("/api/visto", json={}).json() == {"ok": True}
    assert c.post("/api/visto", json={}).json() == {"ok": True}
    assert c.post("/api/visto", json={"id": "v1"}).json() == {"ok": True}
    ab = painel.get("/api/painel/desempenho").json()["aberturas"]
    por = {a["id"]: a["n"] for a in ab}
    assert por == {"": 2, "v1": 1}
    assert set(ab[0]) == {"dia", "id", "n"}          # só o dia, o imóvel e o total


def test_r86_visto_recusa_imovel_inexistente_ou_nao_publicado(painel, c):
    assert c.post("/api/visto", json={"id": "naoexiste"}).status_code == 400
    assert c.post("/api/visto", json={"id": "../x"}).status_code == 400


def test_r86_desempenho_so_para_o_painel(c):
    assert c.get("/api/painel/desempenho").status_code in (401, 403)


def test_r86_campos_novos_chegam_ao_site(painel, c):
    extra = dict(final="aluguel", per="dia", cm=[{"k": "cama", "n": "Quarto 1", "m2": 9, "o": "pega sol de manhã"}],
                 ot=[{"k": "piscina", "n": "Piscina"}], onde={"t": "cf", "n": "Residencial Teste", "e": "Rua do condomínio, 10"})
    publicar(painel, imovel("n1", **extra))
    i = [x for x in c.get("/api/estado").json()["imoveis"] if x["id"] == "n1"][0]
    for k, v in extra.items():
        assert i[k] == v, k


def test_r87i_comodo_com_quantidade_e_m2_de_cada_unidade_chega_ao_site(painel, c):
    cm = [{"k": "cama", "n": "Quarto", "q": 3, "ms": [12, 18, 15]}, {"k": "suite", "n": "Suíte", "m2": 20}, {"k": "garagem", "n": "Garagem", "q": 2}]
    publicar(painel, imovel("n2", cm=cm))
    i = [x for x in c.get("/api/estado").json()["imoveis"] if x["id"] == "n2"][0]
    assert i["cm"] == cm


def test_r86_cep_preenche_endereco_so_para_o_painel(painel, c, monkeypatch):
    import app as erv
    monkeypatch.setattr(erv, "_viacep", lambda cep: {"logradouro": "Rua Teste", "bairro": "Centro", "localidade": "Osório", "uf": "RS"})
    assert c.get("/api/painel/cep/95520000").status_code in (401, 403)
    r = painel.get("/api/painel/cep/95520-000")
    assert r.status_code == 200 and r.json() == {"rua": "Rua Teste", "bairro": "Centro", "cidade": "Osório", "uf": "RS"}
    assert painel.get("/api/painel/cep/123").status_code == 400
    monkeypatch.setattr(erv, "_viacep", lambda cep: {"erro": True})
    assert painel.get("/api/painel/cep/95520000").status_code == 404
    def cai(cep): raise OSError("sem rede")
    monkeypatch.setattr(erv, "_viacep", cai)
    assert painel.get("/api/painel/cep/95520000").status_code == 502


def test_r86k_foto_livre_tem_que_ser_booleano():
    import app as A
    base = {"id": "x1", "tipo": "casa", "cidade": "Santo Antônio da Patrulha", "preco": 1}
    ok = dict(base, fotos=[{"s": "midia/a.webp", "l": True}, {"s": "midia/b.webp", "l": False}, {"s": "midia/c.webp"}])
    ruim = dict(base, fotos=[{"s": "midia/a.webp", "l": "sim"}])
    assert A.campo_errado(ruim) == "fotos"
    assert A.campo_errado(ok) != "fotos"


def test_r88_painel_comeca_em_desempenho_com_dica_unica_e_itens_com_quantidade():
    """R88 (John 01/12): Desempenho é a aba inicial e a primeira da barra; uma dica por vez em ciclo (só site no ar);
    botão Enviar site; "O que o imóvel tem" com quantidade e observação por unidade, resumida no site."""
    import pathlib, re
    raiz = pathlib.Path(__file__).resolve().parents[2] / "site"
    c = (raiz / "painel" / "c.js").read_text(encoding="utf-8")
    assert "var DICA88 = null, ABA = 'desempenho'" in c
    nav = c[c.index("function tabs()"):c.index("function telaLista()")]
    assert nav.index("b('desempenho'") < nav.index("b('imoveis'") < nav.index("b('contatos'") < nav.index("b('site'")
    assert "if (!srv()) return { idx: -2, t: 'Adicione imóveis.'" in c            # amostra = exemplo zerado
    assert "Responda ainda hoje." in c and "quem responde no mesmo dia" not in c      # frase da dica 1 sem afirmação sem fonte
    assert "(ult + i + DICAS.length) % DICAS.length" in c                             # ciclo: depois da 5ª volta a 1ª
    assert "Enviar site" in c and "wa.me/?text=" in c
    p = (raiz / "ponte.js").read_text(encoding="utf-8")
    assert "juntaObs88" in p and "q + ' ' + plural86(r.n).toLowerCase()" in p


def test_r88b_botao_enviar_na_altura_do_polegar_dicas_sem_imovel_novo_e_favicon_do_erivelto():
    """R88b (John 02/12): Enviar site colado embaixo; dicas abaixo dos 4 números; sem a dica de imóvel novo; favicon = logo do Erivelto."""
    import pathlib
    raiz = pathlib.Path(__file__).resolve().parents[2] / "site"
    c = (raiz / "painel" / "c.js").read_text(encoding="utf-8")
    tela = c[c.index("function telaDesempenho()"):c.index("function fnPadrao()")]
    assert tela.index("htmlDica88(dica)") > tela.index("contatos novos")          # dica abaixo dos números
    assert tela.index('class="btn enviar"') > tela.index("htmlDica88(dica)")        # botão por último (embaixo)
    assert "var im = c.novo;" not in c and "idadeDias" not in c                                # dica 3 fora
    css = (raiz / "painel" / "c.css").read_text(encoding="utf-8")
    assert "position:sticky;bottom:12px" in css
    for f in ("index.html", "painel/index.html"):
        assert 'rel="icon" href="favicon.ico"' in (raiz / f).read_text(encoding="utf-8")
    assert (raiz / "favicon-192.png").stat().st_size > 1000
    assert "nl12" in (raiz / "ponte.css").read_text(encoding="utf-8")                # perto em blocos (A)
