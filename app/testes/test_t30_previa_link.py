"""T30: prévia do link (WhatsApp, Facebook, Instagram, Telegram): etiquetas Open Graph no site e imagem 1200x630.

As redes exigem endereço completo na imagem; o index.html traz {{ORIGEM}} e o servidor troca pelo domínio de quem pediu.
"""
import re

from PIL import Image

from conftest import RAIZ

OG = RAIZ / "site/og.jpg"


def og(html, prop):
    m = re.search(r'<meta (?:property|name)="' + re.escape(prop) + r'" content="([^"]*)">', html)
    return m and m.group(1)


def test_t30_etiquetas_com_endereco_completo_atras_do_tunel(c):
    # o túnel do Cloudflare entrega em http, com X-Forwarded-Proto: https
    r = c.get("/", headers={"host": "eriveltosantosimoveis.com.br", "x-forwarded-proto": "https"})
    assert r.status_code == 200 and "{{ORIGEM}}" not in r.text
    assert og(r.text, "og:image") == "https://eriveltosantosimoveis.com.br/og.jpg?v=1"
    assert og(r.text, "og:url") == "https://eriveltosantosimoveis.com.br/"
    assert og(r.text, "og:title") == "Erivelto Santos · Corretor de imóveis em Santo Antônio da Patrulha"
    assert og(r.text, "og:description") == og(r.text, "description") and "CRECI 63.464" in og(r.text, "og:description")
    assert len(og(r.text, "og:description")) <= 160            # o WhatsApp mostra umas 2 linhas
    for prop, valor in (("og:type", "website"), ("og:locale", "pt_BR"), ("og:image:width", "1200"), ("og:image:height", "630"),
                        ("og:image:type", "image/jpeg"), ("twitter:card", "summary_large_image")):
        assert og(r.text, prop) == valor, prop
    assert og(r.text, "og:image:alt")


def test_t30_outro_dominio_e_etag_separado(c):
    a = c.get("/", headers={"host": "teste.trycloudflare.com", "x-forwarded-proto": "https"})
    b = c.get("/", headers={"host": "eriveltosantosimoveis.com.br", "x-forwarded-proto": "https"})
    assert og(a.text, "og:image") == "https://teste.trycloudflare.com/og.jpg?v=1"
    assert a.headers["etag"] != b.headers["etag"]   # um cache no caminho não troca a prévia de um domínio pela do outro


def test_t30_host_estranho_nao_entra_na_pagina(c):
    r = c.get("/", headers={"host": 'x"><script>alert(1)</script>'})
    assert "<script>alert(1)" not in r.text and og(r.text, "og:image").endswith("/og.jpg?v=1")


def test_t30_imagem_no_tamanho_e_peso_que_o_whatsapp_aceita(c):
    im = Image.open(OG)
    assert im.size == (1200, 630) and im.format == "JPEG" and im.mode == "RGB"
    assert OG.stat().st_size < 300 * 1024                      # acima disso o WhatsApp costuma não mostrar a imagem
    r = c.get("/og.jpg?v=1")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and len(r.content) == OG.stat().st_size


def test_t30_icones_da_aba_e_do_celular(c):
    assert c.get("/favicon.ico").status_code == 200
    r = c.get("/apple-touch-icon.png")
    assert r.status_code == 200 and Image.open(RAIZ / "site/apple-touch-icon.png").size == (180, 180)
