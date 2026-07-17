import streamlit as st
from streamlit.errors import StreamlitAPIException

from services.pdf_builders import gerar_cedula_avaliacao_pdf


def render_cedula_avaliacao():
    col_left, col_mid, col_right = st.columns([0.1, 8, 0.1])
    with col_mid:
        st.title("Cédula de Avaliação de Atendimento")

        with st.expander("Identificação", expanded=False):
            col_inicio, col_fim = st.columns(2)
            with col_inicio:
                numero_inicial_texto = st.text_input(
                    "Número inicial",
                    value="0000",
                    max_chars=4,
                    help="Use 4 dígitos. Ex.: 0001",
                )
            with col_fim:
                numero_final_texto = st.text_input(
                    "Número final",
                    value="0000",
                    max_chars=4,
                    help="Use 4 dígitos. Ex.: 0100",
                )

            unidade = st.text_input("Unidade")

        if st.button("Gerar Cédula de Avaliação"):
            if not (numero_inicial_texto.isdigit() and numero_final_texto.isdigit()):
                st.error("Informe apenas números no intervalo, no formato 0000 a 0000.")
                return

            numero_inicial = int(numero_inicial_texto)
            numero_final = int(numero_final_texto)
            if len(numero_inicial_texto) != 4 or len(numero_final_texto) != 4:
                st.error("O número inicial e o número final devem ter 4 dígitos.")
                return
            if numero_inicial > numero_final:
                st.error("O número inicial não pode ser maior que o número final.")
                return

            pdf_bytes = gerar_cedula_avaliacao_pdf(
                numero_inicial=numero_inicial,
                numero_final=numero_final,
                unidade=unidade,
            )
            st.session_state["cedula_avaliacao_pdf"] = pdf_bytes
            total_cedulas = numero_final - numero_inicial + 1
            st.success(f"{total_cedulas} cédula(s) de avaliação gerada(s).")

        if "cedula_avaliacao_pdf" in st.session_state:
            pdf_bytes = st.session_state["cedula_avaliacao_pdf"]
            try:
                st.pdf(pdf_bytes)
            except StreamlitAPIException:
                st.info("Pré-visualização indisponível. Instale streamlit[pdf].")
            st.download_button(
                "Baixar Cédula de Avaliação",
                data=pdf_bytes,
                file_name="cedula_avaliacao_atendimento.pdf",
                mime="application/pdf",
            )
