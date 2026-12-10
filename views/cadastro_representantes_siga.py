from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from streamlit.errors import StreamlitAPIException

from views.declaracao_nada_consta import _wrap_text

FUSO_RO = ZoneInfo("America/Porto_Velho")


def _hoje() -> date:
    return datetime.now(tz=FUSO_RO).date()

LOGO_PATH = Path(__file__).resolve().parents[1] / "assets" / "logo_inferior_dir.jpg"
MARGEM = 20 * mm

MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

RODAPE_LINHAS = [
    "Av. Farquar, 2986 – Bairro: Pedrinhas",
    "Palácio Rio Madeira (Edifício Rio Cautário – 5º Andar)",
    "Telefone: (069) 3216-5118 - C.E.P. 76.801-470 – Porto Velho/RO",
    "gabinete@idaron.ro.gov.br",
]


def _data_extenso(valor) -> str:
    return f"{valor.day:02d} de {MESES[valor.month - 1]} de {valor.year}"


def _desenhar_cabecalho(c: canvas.Canvas) -> float:
    """Logo no mesmo padrão da Declaração de nada consta. Retorna o y abaixo do logo."""
    page_width, page_height = A4
    y = page_height - MARGEM

    if LOGO_PATH.exists():
        logo = ImageReader(str(LOGO_PATH))
        img_w, img_h = logo.getSize()
        max_w = page_width - 2 * MARGEM
        max_h = 25 * mm
        scale = min(max_w / img_w, max_h / img_h)
        draw_w = img_w * scale
        draw_h = img_h * scale
        y -= draw_h
        c.drawImage(logo, (page_width - draw_w) / 2, y, width=draw_w, height=draw_h, mask="auto")
    return y - 10 * mm


def _desenhar_rodape(c: canvas.Canvas):
    """Linha horizontal + quadro centralizado com o endereço da sede da IDARON."""
    page_width, _ = A4
    tamanho = 9
    entrelinha = 4 * mm
    largura_texto = max(stringWidth(t, "Helvetica", tamanho) for t in RODAPE_LINHAS)
    box_w = largura_texto + 8 * mm
    box_h = entrelinha * len(RODAPE_LINHAS) + 3 * mm
    box_x = (page_width - box_w) / 2
    box_y = 10 * mm

    c.setLineWidth(1)
    c.line(MARGEM, box_y + box_h + 3 * mm, page_width - MARGEM, box_y + box_h + 3 * mm)
    c.setLineWidth(0.5)
    c.setStrokeColorRGB(0.6, 0.6, 0.6)
    c.rect(box_x, box_y, box_w, box_h)
    c.setStrokeColorRGB(0, 0, 0)

    y = box_y + box_h - entrelinha
    for i, linha in enumerate(RODAPE_LINHAS):
        c.setFont("Helvetica", tamanho)
        if i == len(RODAPE_LINHAS) - 1:
            c.setFillColorRGB(0, 0, 0.8)
            c.drawCentredString(page_width / 2, y, linha)
            w = stringWidth(linha, "Helvetica", tamanho)
            c.setStrokeColorRGB(0, 0, 0.8)
            c.line(page_width / 2 - w / 2, y - 0.7, page_width / 2 + w / 2, y - 0.7)
            c.setStrokeColorRGB(0, 0, 0)
            c.setFillColorRGB(0, 0, 0)
        else:
            c.drawCentredString(page_width / 2, y, linha)
        y -= entrelinha


def _titulo(c: canvas.Canvas, y: float, texto: str, tamanho: int = 12) -> float:
    page_width, _ = A4
    c.setFont("Helvetica-Bold", tamanho)
    for linha in _wrap_text(texto, "Helvetica-Bold", tamanho, page_width - 2 * MARGEM):
        c.drawCentredString(page_width / 2, y, linha)
        y -= 6 * mm
    return y


def _campo(c: canvas.Canvas, x: float, y: float, rotulo: str, valor: str, largura: float) -> float:
    """Desenha 'Rótulo: valor' (rótulo em negrito) quebrando o valor em linhas. Retorna o novo y."""
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x, y, rotulo)
    x_valor = x + stringWidth(rotulo, "Helvetica-Bold", 11) + 1.5 * mm
    linhas = _wrap_text(valor or "", "Helvetica", 11, x + largura - x_valor) or [""]
    c.setFont("Helvetica", 11)
    for linha in linhas:
        c.drawString(x_valor, y, linha)
        y -= 5.5 * mm
    return y - 1 * mm


def _assinatura(c: canvas.Canvas, y: float, rotulo: str) -> float:
    page_width, _ = A4
    c.setLineWidth(0.6)
    c.line(page_width / 2 - 55 * mm, y, page_width / 2 + 55 * mm, y)
    y -= 5 * mm
    c.setFont("Helvetica", 11)
    c.drawCentredString(page_width / 2, y, rotulo)
    return y


# ---------------------------------------------------------------------------
# Anexo I da IN 25/2024/IDARON-GAB - Requerimento de cadastro de cônjuge
# ---------------------------------------------------------------------------

TEXTO_REQUERIMENTO_CONJUGE = (
    "O produtor acima qualificado vem requerer o cadastramento de seu cônjuge (conforme "
    "Certidão de Casamento em anexo), como segundo titular da(s) exploração(ões) "
    "agropecuária(s) acima indicada(s), servindo o presente requerimento como instrumento de "
    "anuência e responsabilidade de ambos, que ficam solidariamente responsáveis pela "
    "ocorrência de ilícitos de qualquer natureza relacionados à(s) exploração(ões) "
    "agropecuária(s)."
)


def build_pdf_cadastro_conjuge(d: dict) -> bytes:
    buffer = BytesIO()
    page_width, _ = A4
    largura = page_width - 2 * MARGEM
    c = canvas.Canvas(buffer, pagesize=A4)
    x = MARGEM

    y = _desenhar_cabecalho(c)
    y = _titulo(c, y, "ANEXO I DA INSTRUÇÃO NORMATIVA N. 25/2024/IDARON-GAB")
    y = _titulo(c, y, "REQUERIMENTO DE CADASTRO DE CÔNJUGE (2º Titular)")
    y -= 3 * mm

    y = _titulo(c, y, "QUALIFICAÇÃO DO TITULAR DA EXPLORAÇÃO AGROPECUÁRIA", 11)
    y -= 1 * mm
    y = _campo(c, x, y, "Requerente:", d.get("tit_nome", ""), largura)
    y = _campo(c, x, y, "Endereço:", d.get("tit_endereco", ""), largura)
    y_linha = y
    _campo(c, x, y_linha, "CPF:", d.get("tit_cpf", ""), largura / 2)
    y = _campo(c, x + largura / 2, y_linha, "RG:", d.get("tit_rg", ""), largura / 2)
    y_linha = y
    _campo(c, x, y_linha, "Data do Casamento:", d.get("data_casamento", ""), largura / 2)
    y = _campo(c, x + largura / 2, y_linha, "Regime de bens:", d.get("regime_bens", ""), largura / 2)
    y -= 4 * mm

    y = _titulo(c, y, "QUALIFICAÇÃO DO CÔNJUGE DO TITULAR DA EXPLORAÇÃO AGROPECUÁRIA", 11)
    y -= 1 * mm
    y = _campo(c, x, y, "Cônjuge:", d.get("conj_nome", ""), largura)
    y = _campo(c, x, y, "Endereço:", d.get("conj_endereco", ""), largura)
    y_linha = y
    _campo(c, x, y_linha, "CPF:", d.get("conj_cpf", ""), largura / 2)
    y = _campo(c, x + largura / 2, y_linha, "RG:", d.get("conj_rg", ""), largura / 2)
    y -= 3 * mm

    y = _campo(c, x, y, "Exploração(ões) contemplada(s):", d.get("exploracoes", ""), largura)
    y -= 2 * mm
    y = _campo(c, x, y, "Estado Civil:", d.get("estado_civil", ""), largura)

    c.setFont("Helvetica", 11)
    for linha in _wrap_text(TEXTO_REQUERIMENTO_CONJUGE, "Helvetica", 11, largura):
        c.drawString(x, y, linha)
        y -= 5.5 * mm
    y -= 4 * mm

    y = _campo(
        c, x, y, "Nota:",
        d.get("nota") or "Informação sobre a existência de 2º titular eventualmente já cadastrado.",
        largura,
    )
    y -= 4 * mm

    c.setFont("Helvetica", 11)
    c.drawRightString(page_width - MARGEM, y, d.get("local_data", ""))
    y -= 18 * mm

    y = _assinatura(c, y, "Assinatura do Requerente")
    y -= 15 * mm
    _assinatura(c, y, "Assinatura do Cônjuge")

    _desenhar_rodape(c)

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()


def _render_form_conjuge():
    st.markdown("### Requerimento de cadastro de cônjuge (2º titular)")
    st.caption("Anexo I da Instrução Normativa n. 25/2024/IDARON-GAB")
    st.session_state.setdefault("rsc_show_page", False)
    st.session_state.setdefault("rsc_page_data", {})

    with st.form("form_cadastro_conjuge"):
        st.markdown("**Qualificação do titular da exploração agropecuária**")
        st.text_input("Requerente", key="rsc_tit_nome")
        st.text_input("Endereço", key="rsc_tit_endereco")
        col1, col2 = st.columns(2)
        with col1:
            st.text_input("CPF", key="rsc_tit_cpf")
        with col2:
            st.text_input("RG", key="rsc_tit_rg")
        col3, col4 = st.columns(2)
        with col3:
            st.date_input(
                "Data do casamento", key="rsc_data_casamento", value=None,
                min_value=date(1900, 1, 1), format="DD/MM/YYYY",
            )
        with col4:
            st.text_input("Regime de bens", key="rsc_regime_bens")

        st.markdown("---")
        st.markdown("**Qualificação do cônjuge do titular**")
        st.text_input("Cônjuge", key="rsc_conj_nome")
        st.checkbox("Mesmo endereço do requerente", key="rsc_conj_mesmo_endereco", value=True)
        st.text_input("Endereço do cônjuge (se diferente)", key="rsc_conj_endereco")
        col5, col6 = st.columns(2)
        with col5:
            st.text_input("CPF", key="rsc_conj_cpf")
        with col6:
            st.text_input("RG", key="rsc_conj_rg")

        st.markdown("---")
        st.text_area("Exploração(ões) contemplada(s)", key="rsc_exploracoes", height=80)
        st.text_input("Estado civil", key="rsc_estado_civil", value="Casado")
        st.text_area(
            "Nota (2º titular eventualmente já cadastrado)",
            key="rsc_nota",
            placeholder="Informação sobre a existência de 2º titular eventualmente já cadastrado.",
            height=68,
        )
        col7, col8 = st.columns(2)
        with col7:
            st.text_input("Local", key="rsc_local")
        with col8:
            st.date_input("Data", key="rsc_data", value=_hoje(), format="DD/MM/YYYY")

        submitted = st.form_submit_button("Gerar")

    if submitted:
        ss = st.session_state

        def txt(chave):
            return (ss.get(chave) or "").strip()

        data_casamento = ss.get("rsc_data_casamento")
        tit_endereco = txt("rsc_tit_endereco")
        conj_endereco = tit_endereco if ss.get("rsc_conj_mesmo_endereco") else txt("rsc_conj_endereco")
        local = txt("rsc_local")
        data_valor = ss.get("rsc_data") or _hoje()

        ss["rsc_page_data"] = {
            "tit_nome": txt("rsc_tit_nome").upper(),
            "tit_endereco": tit_endereco,
            "tit_cpf": txt("rsc_tit_cpf"),
            "tit_rg": txt("rsc_tit_rg"),
            "data_casamento": data_casamento.strftime("%d/%m/%Y") if data_casamento else "",
            "regime_bens": txt("rsc_regime_bens"),
            "conj_nome": txt("rsc_conj_nome").upper(),
            "conj_endereco": conj_endereco,
            "conj_cpf": txt("rsc_conj_cpf"),
            "conj_rg": txt("rsc_conj_rg"),
            "exploracoes": " ".join(txt("rsc_exploracoes").split()),
            "estado_civil": txt("rsc_estado_civil"),
            "nota": " ".join(txt("rsc_nota").split()),
            "local_data": f"{local + ', ' if local else ''}{_data_extenso(data_valor)}.",
        }
        ss["rsc_show_page"] = True

    if st.session_state.get("rsc_show_page"):
        st.markdown("#### Página de impressão")
        pdf_bytes = build_pdf_cadastro_conjuge(st.session_state["rsc_page_data"])
        try:
            st.pdf(pdf_bytes)
        except StreamlitAPIException:
            st.info(
                "Pré-visualização de PDF indisponível neste ambiente. "
                "Para habilitar, instale: pip install streamlit[pdf]"
            )
        st.download_button(
            "Baixar PDF",
            data=pdf_bytes,
            file_name="requerimento_cadastro_conjuge.pdf",
            mime="application/pdf",
        )


# ---------------------------------------------------------------------------
# Página: cada formulário é habilitado por um checkbox
# ---------------------------------------------------------------------------

FORMULARIOS = [
    ("rsc_chk_conjuge", "Requerimento de cadastro de cônjuge (2º titular)", _render_form_conjuge),
]


def render_cadastro_representantes_siga():
    _, col_meio, _ = st.columns([0.1, 8, 0.1])
    with col_meio:
        st.markdown("## Cadastro de representantes no SIGA")
        st.caption("Selecione os formulários que deseja preencher.")
        for chave, rotulo, _ in FORMULARIOS:
            st.checkbox(rotulo, key=chave)

        for chave, _, render_form in FORMULARIOS:
            if st.session_state.get(chave):
                st.markdown("---")
                render_form()
