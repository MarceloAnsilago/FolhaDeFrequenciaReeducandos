from io import BytesIO
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


COLUNAS_AVALIACAO = ["Ruim", "Regular", "Bom", "Ótimo"]
LOGO_PATH = Path("assets/logo_inferior_dir.jpg")


def _draw_checkbox(c, x, y, size=4.5 * mm):
    c.rect(x, y, size, size, fill=0)


def _draw_compact_header(c, y_top):
    largura_pagina, _ = A4
    margin = 15 * mm
    rect_h = 30 * mm
    rect_w = largura_pagina - 2 * margin
    rect_x = margin
    rect_y = y_top - rect_h

    if LOGO_PATH.exists():
        logo = ImageReader(str(LOGO_PATH))
        w_px, h_px = logo.getSize()
        max_w = rect_w * 0.8
        max_h = 32 * mm
        scale = min(max_w / w_px, max_h / h_px)
        logo_w = w_px * scale
        logo_h = h_px * scale
        img_x = rect_x + (rect_w - logo_w) / 2
        img_y = rect_y + (rect_h - logo_h) / 2 - 2 * mm
        c.drawImage(
            logo,
            img_x,
            img_y,
            logo_w,
            logo_h,
            mask="auto",
        )

    return rect_y


def _draw_unidade(c, x, y, width, unidade):
    height = 10 * mm
    c.rect(x, y - height, width, height, fill=0)
    c.setFont("Helvetica-Bold", 6.8)
    c.drawString(x + 2 * mm, y - 3.6 * mm, "UNIDADE:")
    c.setFont("Helvetica", 7.6)
    c.drawString(x + 2 * mm, y - 7.2 * mm, str(unidade or ""))
    return y - height


def _draw_avaliacao(c, x, y, width):
    height = 19 * mm
    largura_coluna = width / len(COLUNAS_AVALIACAO)
    c.setLineWidth(0.8)
    c.rect(x, y - height, width, height, fill=0)
    c.setFont("Helvetica-Bold", 7.8)
    c.drawString(x + 2 * mm, y - 4.5 * mm, "AVALIAÇÃO DO ATENDIMENTO:")

    checkbox_size = 4.5 * mm
    label_y = y - 13.6 * mm
    for index, coluna in enumerate(COLUNAS_AVALIACAO):
        x0 = x + index * largura_coluna
        if index > 0:
            c.line(x0, y - height, x0, y - 7 * mm)
        checkbox_x = x0 + 9 * mm
        _draw_checkbox(c, checkbox_x, y - 15.8 * mm, checkbox_size)
        c.setFont("Helvetica", 8)
        c.drawString(checkbox_x + checkbox_size + 3 * mm, label_y, coluna.upper())

    return y - height


def _draw_observacoes(c, x, y, width):
    height = 30 * mm
    c.rect(x, y - height, width, height, fill=0)
    c.setFont("Helvetica-Bold", 7.4)
    c.drawString(x + 2 * mm, y - 4.5 * mm, "SUGESTÕES, ELOGIOS, CRÍTICAS E OBSERVAÇÕES:")

    c.setLineWidth(0.4)
    for index in range(4):
        linha_y = y - 10 * mm - index * 5.5 * mm
        c.line(x + 4 * mm, linha_y, x + width - 4 * mm, linha_y)
    c.setLineWidth(0.8)
    return y - height


def desenhar_cedula_avaliacao(
    c,
    y_top,
    numero="",
    intervalo="",
    unidade="",
):
    largura_pagina, _ = A4
    margem = 15 * mm
    largura_util = largura_pagina - 2 * margem
    x_centro = largura_pagina / 2

    c.setTitle("Cédula de Avaliação de Atendimento")
    y = _draw_compact_header(c, y_top) - 4 * mm

    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(x_centro, y, "CÉDULA DE AVALIAÇÃO DE ATENDIMENTO")

    y -= 5.5 * mm
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(x_centro, y, f"Número {numero} de {intervalo}")

    y -= 6 * mm
    c.setFont("Helvetica", 7.3)
    c.drawCentredString(x_centro, y, "Marque um quadradinho para avaliar o atendimento.")

    y -= 7 * mm
    y = _draw_unidade(c, margem, y, largura_util, unidade)

    y -= 4 * mm
    y = _draw_avaliacao(c, margem, y, largura_util)

    y -= 6 * mm
    _draw_observacoes(c, margem, y, largura_util)


def _draw_linha_corte(c):
    largura_pagina, altura_pagina = A4
    margem = 15 * mm
    y = altura_pagina / 2
    c.saveState()
    c.setDash(3, 3)
    c.setLineWidth(0.5)
    c.line(margem, y, largura_pagina - margem, y)
    c.restoreState()


def gerar_pdf_cedula_avaliacao(
    numero_inicial=0,
    numero_final=0,
    unidade="",
):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    _, altura_pagina = A4
    intervalo = f"{numero_inicial:04d} a {numero_final:04d}"
    posicoes_y = [altura_pagina - 6 * mm, altura_pagina / 2 - 3 * mm]

    for index, numero in enumerate(range(numero_inicial, numero_final + 1)):
        if index % 2 == 0:
            _draw_linha_corte(c)
        desenhar_cedula_avaliacao(
            c,
            y_top=posicoes_y[index % 2],
            numero=f"{numero:04d}",
            intervalo=intervalo,
            unidade=unidade,
        )
        if index % 2 == 1:
            c.showPage()

    total = numero_final - numero_inicial + 1
    if total % 2 == 1:
        c.showPage()

    c.save()
    buffer.seek(0)
    return buffer.getvalue()
