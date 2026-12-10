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
# Anexos da IN 25/2024/IDARON-GAB - requerimentos de cadastro de 2º titular
# ---------------------------------------------------------------------------

NOTA_PADRAO = "Informação sobre a existência de 2º titular eventualmente já cadastrado."

ANEXO_CONJUGE = {
    "prefixo": "rsc",
    "anexo": "ANEXO I DA INSTRUÇÃO NORMATIVA N. 25/2024/IDARON-GAB",
    "subtitulo": "REQUERIMENTO DE CADASTRO DE CÔNJUGE (2º Titular)",
    "titulo_form": "Requerimento de cadastro de cônjuge (2º titular)",
    "caption": "Anexo I da Instrução Normativa n. 25/2024/IDARON-GAB",
    "secao_2": "QUALIFICAÇÃO DO CÔNJUGE DO TITULAR DA EXPLORAÇÃO AGROPECUÁRIA",
    "secao_2_form": "Qualificação do cônjuge do titular",
    "pessoa": "Cônjuge",
    "rotulo_data": "Data do Casamento:",
    "rotulo_data_form": "Data do casamento",
    "tem_regime_bens": True,
    "estado_civil": "Casado",
    "texto": (
        "O produtor acima qualificado vem requerer o cadastramento de seu cônjuge (conforme "
        "Certidão de Casamento em anexo), como segundo titular da(s) exploração(ões) "
        "agropecuária(s) acima indicada(s), servindo o presente requerimento como instrumento de "
        "anuência e responsabilidade de ambos, que ficam solidariamente responsáveis pela "
        "ocorrência de ilícitos de qualquer natureza relacionados à(s) exploração(ões) "
        "agropecuária(s)."
    ),
    "arquivo": "requerimento_cadastro_conjuge.pdf",
}

ANEXO_CONVIVENTE = {
    "prefixo": "rsv",
    "anexo": "ANEXO II DA INSTRUÇÃO NORMATIVA N. 25/2024/IDARON-GAB",
    "subtitulo": "REQUERIMENTO DE CADASTRO DE CONVIVENTE (2º Titular)",
    "titulo_form": "Requerimento de cadastro de convivente (2º titular)",
    "caption": "Anexo II da Instrução Normativa n. 25/2024/IDARON-GAB",
    "secao_2": "QUALIFICAÇÃO DO CONVIVENTE: TITULAR DA EXP. AGROPECUÁRIA",
    "secao_2_form": "Qualificação do convivente",
    "pessoa": "Convivente",
    "rotulo_data": "Data da União Estável/Convivente:",
    "rotulo_data_form": "Data da união estável",
    "tem_regime_bens": False,
    "estado_civil": "União Estável/Convivente",
    "texto": (
        "O requerente acima qualificado vem declarar que constituiu união estável com o "
        "convivente supramencionado e requerer o seu cadastramento, assim reconhecido no presente "
        "termo, o qual será o segundo titular da(s) exploração(ões) agropecuária(s) acima "
        "indicada(s), servindo o presente requerimento como instrumento de anuência e "
        "responsabilidade de ambos, que são solidariamente responsáveis pela ocorrência de "
        "ilícitos de qualquer natureza relacionados à(s) exploração(ões) agropecuária(s)."
    ),
    "arquivo": "requerimento_cadastro_convivente.pdf",
}


def build_pdf_requerimento_2o_titular(cfg: dict, d: dict) -> bytes:
    buffer = BytesIO()
    page_width, _ = A4
    largura = page_width - 2 * MARGEM
    c = canvas.Canvas(buffer, pagesize=A4)
    x = MARGEM

    y = _desenhar_cabecalho(c)
    y = _titulo(c, y, cfg["anexo"])
    y = _titulo(c, y, cfg["subtitulo"])
    y -= 3 * mm

    y = _titulo(c, y, "QUALIFICAÇÃO DO TITULAR DA EXPLORAÇÃO AGROPECUÁRIA", 11)
    y -= 1 * mm
    y = _campo(c, x, y, "Requerente:", d.get("tit_nome", ""), largura)
    y = _campo(c, x, y, "Endereço:", d.get("tit_endereco", ""), largura)
    y_linha = y
    _campo(c, x, y_linha, "CPF:", d.get("tit_cpf", ""), largura / 2)
    y = _campo(c, x + largura / 2, y_linha, "RG:", d.get("tit_rg", ""), largura / 2)
    if cfg["tem_regime_bens"]:
        y_linha = y
        _campo(c, x, y_linha, cfg["rotulo_data"], d.get("data_uniao", ""), largura / 2)
        y = _campo(c, x + largura / 2, y_linha, "Regime de bens:", d.get("regime_bens", ""), largura / 2)
    else:
        y = _campo(c, x, y, cfg["rotulo_data"], d.get("data_uniao", ""), largura)
    y -= 4 * mm

    y = _titulo(c, y, cfg["secao_2"], 11)
    y -= 1 * mm
    y = _campo(c, x, y, f"{cfg['pessoa']}:", d.get("conj_nome", ""), largura)
    y = _campo(c, x, y, "Endereço:", d.get("conj_endereco", ""), largura)
    y_linha = y
    _campo(c, x, y_linha, "CPF:", d.get("conj_cpf", ""), largura / 2)
    y = _campo(c, x + largura / 2, y_linha, "RG:", d.get("conj_rg", ""), largura / 2)
    y -= 3 * mm

    y = _campo(c, x, y, "Exploração(ões) contemplada(s):", d.get("exploracoes", ""), largura)
    y -= 2 * mm
    y = _campo(c, x, y, "Estado Civil:", d.get("estado_civil", ""), largura)

    c.setFont("Helvetica", 11)
    for linha in _wrap_text(cfg["texto"], "Helvetica", 11, largura):
        c.drawString(x, y, linha)
        y -= 5.5 * mm
    y -= 4 * mm

    y = _campo(c, x, y, "Nota:", d.get("nota") or NOTA_PADRAO, largura)
    y -= 4 * mm

    c.setFont("Helvetica", 11)
    c.drawRightString(page_width - MARGEM, y, d.get("local_data", ""))
    y -= 18 * mm

    y = _assinatura(c, y, "Assinatura do Requerente")
    y -= 15 * mm
    _assinatura(c, y, f"Assinatura do {cfg['pessoa']}")

    _desenhar_rodape(c)

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()


def build_pdf_cadastro_conjuge(d: dict) -> bytes:
    return build_pdf_requerimento_2o_titular(ANEXO_CONJUGE, d)


def build_pdf_cadastro_convivente(d: dict) -> bytes:
    return build_pdf_requerimento_2o_titular(ANEXO_CONVIVENTE, d)


def _render_form_2o_titular(cfg: dict):
    p = cfg["prefixo"]
    pessoa = cfg["pessoa"]
    st.markdown(f"### {cfg['titulo_form']}")
    st.caption(cfg["caption"])
    st.session_state.setdefault(f"{p}_show_page", False)
    st.session_state.setdefault(f"{p}_page_data", {})

    with st.form(f"form_{p}"):
        st.markdown("**Qualificação do titular da exploração agropecuária**")
        st.text_input("Requerente", key=f"{p}_tit_nome")
        st.text_input("Endereço", key=f"{p}_tit_endereco")
        col1, col2 = st.columns(2)
        with col1:
            st.text_input("CPF", key=f"{p}_tit_cpf")
        with col2:
            st.text_input("RG", key=f"{p}_tit_rg")
        col3, col4 = st.columns(2)
        with col3:
            st.date_input(
                cfg["rotulo_data_form"], key=f"{p}_data_uniao", value=None,
                min_value=date(1900, 1, 1), format="DD/MM/YYYY",
            )
        if cfg["tem_regime_bens"]:
            with col4:
                st.text_input("Regime de bens", key=f"{p}_regime_bens")

        st.markdown("---")
        st.markdown(f"**{cfg['secao_2_form']}**")
        st.text_input(pessoa, key=f"{p}_conj_nome")
        st.checkbox("Mesmo endereço do requerente", key=f"{p}_conj_mesmo_endereco", value=True)
        st.text_input(f"Endereço do {pessoa.lower()} (se diferente)", key=f"{p}_conj_endereco")
        col5, col6 = st.columns(2)
        with col5:
            st.text_input("CPF", key=f"{p}_conj_cpf")
        with col6:
            st.text_input("RG", key=f"{p}_conj_rg")

        st.markdown("---")
        st.text_area("Exploração(ões) contemplada(s)", key=f"{p}_exploracoes", height=80)
        st.text_input("Estado civil", key=f"{p}_estado_civil", value=cfg["estado_civil"])
        st.text_area(
            "Nota (2º titular eventualmente já cadastrado)",
            key=f"{p}_nota",
            placeholder=NOTA_PADRAO,
            height=68,
        )
        col7, col8 = st.columns(2)
        with col7:
            st.text_input("Local", key=f"{p}_local")
        with col8:
            st.date_input("Data", key=f"{p}_data", value=_hoje(), format="DD/MM/YYYY")

        submitted = st.form_submit_button("Gerar")

    if submitted:
        ss = st.session_state

        def txt(campo):
            return (ss.get(f"{p}_{campo}") or "").strip()

        data_uniao = ss.get(f"{p}_data_uniao")
        tit_endereco = txt("tit_endereco")
        conj_endereco = tit_endereco if ss.get(f"{p}_conj_mesmo_endereco") else txt("conj_endereco")
        local = txt("local")
        data_valor = ss.get(f"{p}_data") or _hoje()

        ss[f"{p}_page_data"] = {
            "tit_nome": txt("tit_nome").upper(),
            "tit_endereco": tit_endereco,
            "tit_cpf": txt("tit_cpf"),
            "tit_rg": txt("tit_rg"),
            "data_uniao": data_uniao.strftime("%d/%m/%Y") if data_uniao else "",
            "regime_bens": txt("regime_bens"),
            "conj_nome": txt("conj_nome").upper(),
            "conj_endereco": conj_endereco,
            "conj_cpf": txt("conj_cpf"),
            "conj_rg": txt("conj_rg"),
            "exploracoes": " ".join(txt("exploracoes").split()),
            "estado_civil": txt("estado_civil"),
            "nota": " ".join(txt("nota").split()),
            "local_data": f"{local + ', ' if local else ''}{_data_extenso(data_valor)}.",
        }
        ss[f"{p}_show_page"] = True

    if st.session_state.get(f"{p}_show_page"):
        st.markdown("#### Página de impressão")
        pdf_bytes = build_pdf_requerimento_2o_titular(cfg, st.session_state[f"{p}_page_data"])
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
            file_name=cfg["arquivo"],
            mime="application/pdf",
            key=f"{p}_download",
        )


# ---------------------------------------------------------------------------
# Página: cada formulário é habilitado por um checkbox
# ---------------------------------------------------------------------------

FORMULARIOS = [
    ("rsc_chk_conjuge", ANEXO_CONJUGE),
    ("rsv_chk_convivente", ANEXO_CONVIVENTE),
]


def _manter_um_marcado(chave_marcada: str):
    """Ao marcar um checkbox, desmarca os demais (um formulário por vez)."""
    if st.session_state.get(chave_marcada):
        for chave, _ in FORMULARIOS:
            if chave != chave_marcada:
                st.session_state[chave] = False


def render_cadastro_representantes_siga():
    _, col_meio, _ = st.columns([0.1, 8, 0.1])
    with col_meio:
        st.markdown("## Cadastro de representantes no SIGA")
        st.caption("Selecione o formulário que deseja preencher.")
        for chave, cfg in FORMULARIOS:
            st.checkbox(
                cfg["titulo_form"], key=chave,
                on_change=_manter_um_marcado, args=(chave,),
            )

        for chave, cfg in FORMULARIOS:
            if st.session_state.get(chave):
                st.markdown("---")
                _render_form_2o_titular(cfg)
