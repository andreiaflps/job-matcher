from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parent
WORKFLOW_HEADER = """
<header class="workflow-header">
    <strong>Job Matcher</strong>
    <nav aria-label="Etapas">
        <ol class="steps">
            <li><button data-page="0" aria-label="Diagnóstico"><span class="step-number">1</span><span class="step-label">Diagnóstico</span></button></li>
            <li><span class="step-divider" aria-hidden="true">›</span><button data-page="1" aria-label="Revisão guiada"><span class="step-number">2</span><span class="step-label">Revisão</span></button></li>
            <li><span class="step-divider" aria-hidden="true">›</span><button data-page="2" aria-label="Sugestões"><span class="step-number">3</span><span class="step-label">Sugestões</span></button></li>
        </ol>
    </nav>
</header>
"""
HTML = WORKFLOW_HEADER + '<div id="screen"></div>'


def cabecalho_entrada():
    return (
        WORKFLOW_HEADER.replace('data-page="0"', 'aria-current="step"')
        .replace('data-page="1"', 'disabled')
        .replace('data-page="2"', 'disabled')
    )


def nota_aderencia(resultado):
    from ia import PONTOS_ADERENCIA

    return round(100 * sum(PONTOS_ADERENCIA[item.status] for item in resultado.requisitos)
                 / len(resultado.requisitos))


def exibir_diagnostico(resultado, nome_cv, texto_cv, *, chave, comparacao, erro, resposta,
                       competencias, disc_concluido, disc_aberto, abrir_disc):
    nota_original = nota_aderencia(resultado)
    if comparacao is not None:
        comparacao = {**comparacao, "nota": max(nota_original, comparacao["nota"])}
    componente = st.components.v2.component(
        "job_matcher",
        html=HTML,
        css=(ROOT / "job_matcher.css").read_text(encoding="utf-8"),
        js=(ROOT / "job_matcher.js").read_text(encoding="utf-8"),
    )
    componente(
        key=chave,
        data={
            "id": chave,
            "cargo": resultado.cargo or "Vaga desejada",
            "arquivo": nome_cv,
            "textoCv": texto_cv.strip(),
            "nota": nota_original,
            "totais": [
                sum(item.status == status for item in resultado.requisitos)
                for status in ("atendido", "parcial", "sem_evidencia")
            ],
            "requisitos": [
                {"id": indice, **item.model_dump()}
                for indice, item in enumerate(resultado.requisitos)
            ],
            "comparacao": comparacao,
            "competencias": competencias,
            "erro": erro,
            "resposta": resposta,
            "discConcluido": disc_concluido,
            "discAberto": disc_aberto,
        },
        on_reanalisar_change=lambda: None,
        on_abrir_disc_change=abrir_disc,
    )
