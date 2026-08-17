from datetime import datetime
from io import BytesIO
from pathlib import Path

import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from streamlit.errors import StreamlitAPIException


DECLARACAO_RESTITUICAO = (
    "Declaro estar ciente de que a prestação de informações falsas ou a apresentação de "
    "documentos inidôneos poderá acarretar o indeferimento do pedido e a adoção das medidas "
    "administrativas, civis e penais cabíveis. Declaro em oportuno que não existe processo de "
    "restituição do(s) DARE(s) indicado(s), em andamento no âmbito da IDARON."
)


def _wrap_text(text: str, font_name: str, font_size: int, max_width: float) -> list[str]:
    linhas = []
    for paragrafo in text.splitlines():
        palavras = paragrafo.split()
        if not palavras:
            linhas.append("")
            continue

        linha = palavras[0]
        for palavra in palavras[1:]:
            tentativa = f"{linha} {palavra}"
            if stringWidth(tentativa, font_name, font_size) <= max_width:
                linha = tentativa
            else:
                linhas.append(linha)
                linha = palavra
        linhas.append(linha)
    return linhas


def _line_value(value: str = "", min_chars: int = 28) -> str:
    return value.strip() if value.strip() else "_" * min_chars


def build_pdf_restituicao(data: dict, logo_path: Path | None = None) -> bytes:
    buffer = BytesIO()
    page_width, page_height = A4
    c = canvas.Canvas(buffer, pagesize=A4)

    margin_x = 17 * mm
    y = page_height - 16 * mm
    line_h = 6 * mm
    max_w = page_width - (2 * margin_x)

    def ensure_space(required: float) -> None:
        nonlocal y
        if y - required < 18 * mm:
            c.showPage()
            y = page_height - 16 * mm

    def draw_center(text: str, font: str = "Helvetica-Bold", size: int = 11, gap: float = 7 * mm) -> None:
        nonlocal y
        ensure_space(gap)
        c.setFont(font, size)
        c.drawCentredString(page_width / 2, y, text)
        y -= gap

    def draw_section(title: str) -> None:
        nonlocal y
        ensure_space(10 * mm)
        y -= 2 * mm
        c.setFont("Helvetica-Bold", 10)
        c.drawString(margin_x, y, title)
        y -= line_h

    def draw_label_value(label: str, value: str, y_pos: float | None = None) -> None:
        nonlocal y
        if y_pos is not None:
            y = y_pos
        ensure_space(line_h)
        label_text = f"{label} "
        c.setFont("Helvetica-Bold", 10)
        c.drawString(margin_x, y, label_text)
        c.setFont("Helvetica", 10)
        c.drawString(margin_x + stringWidth(label_text, "Helvetica-Bold", 10), y, value)
        y -= line_h

    def draw_wrapped_lines(text: str, blank_lines: int = 1) -> None:
        nonlocal y
        c.setFont("Helvetica", 10)
        lines = _wrap_text(text, "Helvetica", 10, max_w)
        if not lines and blank_lines:
            lines = ["_" * 95 for _ in range(blank_lines)]

        for linha in lines:
            ensure_space(line_h)
            c.drawString(margin_x, y, linha if linha else "_" * 95)
            y -= line_h

        for _ in range(max(blank_lines - len(lines), 0)):
            ensure_space(line_h)
            c.drawString(margin_x, y, "_" * 95)
            y -= line_h

    def draw_checkbox(label: str, checked: bool, x_pos: float, y_pos: float) -> float:
        box = 4 * mm
        c.rect(x_pos, y_pos - 3 * mm, box, box)
        if checked:
            c.setFont("Helvetica-Bold", 12)
            c.drawString(x_pos + 0.8 * mm, y_pos - 2.3 * mm, "X")
        c.setFont("Helvetica", 10)
        c.drawString(x_pos + box + 2 * mm, y_pos - 1.8 * mm, label)
        return x_pos + box + 2 * mm + stringWidth(label, "Helvetica", 10) + 9 * mm

    draw_center("ANEXO I", size=10, gap=6 * mm)
    draw_center("REQUERIMENTO DE RESTITUIÇÃO", size=12, gap=10 * mm)

    draw_section("1. IDENTIFICAÇÃO DO REQUERENTE")
    draw_label_value("Nome:", _line_value(data.get("nome", ""), 68))

    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x, y, "RG: ")
    c.setFont("Helvetica", 10)
    c.drawString(margin_x + 8 * mm, y, _line_value(data.get("rg", ""), 22))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x + 70 * mm, y, "CPF: ")
    c.setFont("Helvetica", 10)
    c.drawString(margin_x + 82 * mm, y, _line_value(data.get("cpf", ""), 24))
    y -= line_h

    draw_label_value("Endereço:", _line_value(data.get("endereco", ""), 62))

    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x, y, "Município: ")
    c.setFont("Helvetica", 10)
    c.drawString(margin_x + 24 * mm, y, _line_value(data.get("municipio", ""), 35))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x + 117 * mm, y, "UF: ")
    c.setFont("Helvetica", 10)
    c.drawString(margin_x + 126 * mm, y, _line_value(data.get("uf", ""), 5))
    y -= line_h

    draw_label_value("Telefone:", _line_value(data.get("telefone", ""), 44))
    draw_label_value("E-mail:", _line_value(data.get("email", ""), 50))

    draw_section("2. TIPO DE RECOLHIMENTO")
    x_checks = margin_x
    x_checks = draw_checkbox("Taxa", data.get("tipo_recolhimento") == "Taxa", x_checks, y)
    draw_checkbox("Multa", data.get("tipo_recolhimento") == "Multa", x_checks, y)
    y -= line_h

    draw_section("3. IDENTIFICAÇÃO DO PAGAMENTO")
    draw_label_value("Número do DARE / Código de Barras:", _line_value(data.get("codigo_barras", ""), 40))
    draw_wrapped_lines(data.get("codigo_barras_complemento", ""), blank_lines=1)

    draw_section("4. JUSTIFICATIVA DO PEDIDO")
    draw_wrapped_lines(data.get("justificativa", ""), blank_lines=4)

    draw_section("5. DADOS BANCÁRIOS PARA RESTITUIÇÃO")
    draw_label_value("Banco:", _line_value(data.get("banco", ""), 58))

    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x, y, "Agência: ")
    c.setFont("Helvetica", 10)
    c.drawString(margin_x + 20 * mm, y, _line_value(data.get("agencia", ""), 22))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x + 83 * mm, y, "Dígito Verificador: ")
    c.setFont("Helvetica", 10)
    c.drawString(margin_x + 122 * mm, y, _line_value(data.get("agencia_dv", ""), 10))
    y -= line_h

    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x, y, "Conta: ")
    c.setFont("Helvetica", 10)
    c.drawString(margin_x + 15 * mm, y, _line_value(data.get("conta", ""), 24))
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margin_x + 83 * mm, y, "Dígito Verificador: ")
    c.setFont("Helvetica", 10)
    c.drawString(margin_x + 122 * mm, y, _line_value(data.get("conta_dv", ""), 10))
    y -= line_h

    draw_label_value("Titular da Conta:", _line_value(data.get("titular", ""), 48))
    draw_label_value("CPF do Titular:", _line_value(data.get("cpf_titular", ""), 34))

    draw_section("6. DECLARAÇÃO")
    draw_wrapped_lines(DECLARACAO_RESTITUICAO, blank_lines=0)

    y -= 10 * mm
    draw_center(data.get("local_data", ""), font="Helvetica", size=10, gap=16 * mm)

    sig_w = 78 * mm
    sig_x = (page_width - sig_w) / 2
    c.line(sig_x, y, sig_x + sig_w, y)
    y -= 5 * mm
    c.setFont("Helvetica", 10)
    c.drawCentredString(page_width / 2, y, "Assinatura do Requerente")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.read()


def render_restituicao():
    col_esq, col_meio, col_dir = st.columns([0.1, 8, 0.1])
    with col_meio:
        st.markdown("## Requerimento de Restituição")
        with st.form("form_restituicao"):
            st.markdown("### 1. Identificação do requerente")
            st.text_input("Nome", key="rest_nome")
            col_rg, col_cpf = st.columns(2)
            with col_rg:
                st.text_input("RG", key="rest_rg")
            with col_cpf:
                st.text_input("CPF", key="rest_cpf")
            st.text_input("Endereço", key="rest_endereco")
            col_mun, col_uf = st.columns([4, 1])
            with col_mun:
                st.text_input("Município", key="rest_municipio")
            with col_uf:
                st.text_input("UF", key="rest_uf")
            col_tel, col_email = st.columns(2)
            with col_tel:
                st.text_input("Telefone", key="rest_telefone")
            with col_email:
                st.text_input("E-mail", key="rest_email")

            st.markdown("### 2. Tipo de recolhimento")
            st.radio("Tipo", ["Taxa", "Multa"], key="rest_tipo_recolhimento", horizontal=True)

            st.markdown("### 3. Identificação do pagamento")
            st.text_input("Número do DARE / Código de Barras", key="rest_dare_codigo")
            st.text_area("Complemento da identificação do pagamento", key="rest_dare_complemento", height=70)

            st.markdown("### 4. Justificativa do pedido")
            st.text_area("Justificativa", key="rest_justificativa", height=130)

            st.markdown("### 5. Dados bancários para restituição")
            st.text_input("Banco", key="rest_conta_banco")
            col_ag, col_ag_dv = st.columns([3, 1])
            with col_ag:
                st.text_input("Agência", key="rest_conta_agencia")
            with col_ag_dv:
                st.text_input("Dígito verificador da agência", key="rest_conta_agencia_dv")
            col_conta, col_conta_dv = st.columns([3, 1])
            with col_conta:
                st.text_input("Conta", key="rest_conta")
            with col_conta_dv:
                st.text_input("Dígito verificador da conta", key="rest_conta_dv")
            st.text_input("Titular da conta", key="rest_conta_titular")
            st.text_input("CPF do titular", key="rest_conta_cpf_titular")

            st.markdown("### 6. Declaração")
            st.write(DECLARACAO_RESTITUICAO)

            col_local, col_data = st.columns([2, 1])
            with col_local:
                st.text_input("Local", key="rest_local")
            with col_data:
                st.date_input("Data", key="rest_data", value=datetime.today())

            submitted = st.form_submit_button("Salvar")

        if submitted:
            data = {
                "nome": st.session_state.get("rest_nome", ""),
                "rg": st.session_state.get("rest_rg", ""),
                "cpf": st.session_state.get("rest_cpf", ""),
                "endereco": st.session_state.get("rest_endereco", ""),
                "municipio": st.session_state.get("rest_municipio", ""),
                "uf": st.session_state.get("rest_uf", ""),
                "telefone": st.session_state.get("rest_telefone", ""),
                "email": st.session_state.get("rest_email", ""),
                "tipo_recolhimento": st.session_state.get("rest_tipo_recolhimento", "Taxa"),
                "codigo_barras": st.session_state.get("rest_dare_codigo", ""),
                "codigo_barras_complemento": st.session_state.get("rest_dare_complemento", ""),
                "justificativa": st.session_state.get("rest_justificativa", ""),
                "banco": st.session_state.get("rest_conta_banco", ""),
                "agencia": st.session_state.get("rest_conta_agencia", ""),
                "agencia_dv": st.session_state.get("rest_conta_agencia_dv", ""),
                "conta": st.session_state.get("rest_conta", ""),
                "conta_dv": st.session_state.get("rest_conta_dv", ""),
                "titular": st.session_state.get("rest_conta_titular", ""),
                "cpf_titular": st.session_state.get("rest_conta_cpf_titular", ""),
                "local_data": (
                    f"{st.session_state.get('rest_local', '')}, "
                    f"{st.session_state.get('rest_data', datetime.today()).strftime('%d/%m/%Y')}"
                ).strip(", "),
            }

            pdf_bytes = build_pdf_restituicao(data)
            st.session_state["restituicao_pdf"] = pdf_bytes

            output_dir = Path(__file__).resolve().parents[1] / "pdf"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / "requerimento_restituicao.pdf"
            output_path.write_bytes(pdf_bytes)
            st.session_state["restituicao_pdf_path"] = output_path
            st.success("PDF gerado e salvo.")

        if "restituicao_pdf" in st.session_state:
            st.markdown("### Página de impressão")
            pdf_bytes = st.session_state["restituicao_pdf"]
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
                file_name="requerimento_restituicao.pdf",
                mime="application/pdf",
            )
            if "restituicao_pdf_path" in st.session_state:
                st.caption(f"Salvo em: {st.session_state['restituicao_pdf_path']}")
