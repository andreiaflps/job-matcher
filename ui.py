from pathlib import Path
import streamlit as st


def carregar_css(arquivo="estilos.css"):
    caminho = Path(__file__).parent / arquivo
    css = caminho.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def cartao_secao(etiqueta, titulo, texto):
    st.markdown(
        f"""
        <div class="secao">
            <span class="etiqueta">{etiqueta}</span>
            <h2>{titulo}</h2>
            <p>{texto}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )