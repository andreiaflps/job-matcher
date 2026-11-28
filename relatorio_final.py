from html import escape

import streamlit as st

from disc import PERFIS_BASE
from job_matcher import nota_aderencia


ESTILOS = """
<style>
.jm-report { color:#1f2a44; background:#fff; border:1px solid #e3e7f0; border-radius:16px;
    max-width:1000px; margin:0 auto; padding:clamp(16px,4vw,36px); font:16px/1.5 system-ui,sans-serif; }
.jm-report h1,.jm-report h2,.jm-report h3 { color:#1f2a44; line-height:1.25; padding:0; margin:0 0 12px; }
.jm-report section { border-top:1px solid #e3e7f0; padding-top:20px; margin-top:20px; }
.jm-report .jm-nota { background:#eef1fb; padding:14px; border-radius:12px; }
.jm-report li { margin-bottom:8px; overflow-wrap:anywhere; }
.jm-report .jm-disc { background:#f5effc; padding:14px; border-radius:12px; margin:12px 0; }
.jm-report p { overflow-wrap:anywhere; }
@media print { .jm-report { border:0; padding:0; } .jm-report h2,.jm-report h3 { break-after:avoid; } }
</style>
"""


def lista(itens):
    return "<ul>" + "".join(f"<li>{item}</li>" for item in itens) + "</ul>"


def montar_relatorio(nome_cv, perfil, resultado, comparacao, disc):
    campos = (
        ("Cargo mais recente", perfil.get("cargo_atual")),
        ("Formação", perfil.get("formacao")),
        ("Curso", perfil.get("curso")),
        ("Habilidades", perfil.get("habilidades")),
        ("Certificações", ", ".join(perfil.get("certificacoes") or [])),
        ("Idiomas", ", ".join(perfil.get("idiomas") or [])),
    )
    itens_cv = [f"<strong>{rotulo}</strong> · {escape(str(valor))}" for rotulo, valor in campos if valor]
    for categoria, habilidades in (perfil.get("competencias_tecnicas") or {}).items():
        itens_cv.append(f"<strong>{escape(categoria)}</strong> · {escape(', '.join(habilidades))}")

    antes = nota_aderencia(resultado)
    nota = f"<strong>Nota inicial</strong> · {antes}/100"
    comparacao = dict(comparacao or {})
    for campo in ("status_requisitos", "evidencias_requisitos", "lacunas_requisitos"):
        comparacao[campo] = dict(enumerate(comparacao.get(campo, [])))
    if "nota" in comparacao:
        depois = max(antes, comparacao["nota"])
        nota += f" · <strong>Última reanálise</strong> · {depois}/100 ({depois - antes:+d} pontos)"
    rotulos = {"atendido": "Atendido", "parcial": "Parcial", "sem_evidencia": "Sem evidência"}
    itens_vaga = []
    for indice, requisito in enumerate(resultado.requisitos):
        status = comparacao.get("status_requisitos", {}).get(indice, requisito.status)
        evidencia = comparacao.get("evidencias_requisitos", {}).get(indice) or requisito.evidencia
        lacuna = comparacao.get("lacunas_requisitos", {}).get(indice, requisito.lacuna)
        detalhes = f" · {escape(evidencia)}" if evidencia else ""
        if lacuna and status != "atendido":
            detalhes += f"<br><strong>A complementar</strong> · {escape(lacuna)}"
        itens_vaga.append(f"<strong>{escape(requisito.requisito)}</strong> · {rotulos[status]}{detalhes}")

    dimensoes, pontos, destaques, escopo = disc
    total = sum(pontos.values())
    distribuicao = lista(
        f"<strong>{escape(dimensoes[item]['label'])}</strong> · {valor}/{total} ({valor / total:.0%})"
        for item, valor in pontos.items()
    )
    dossies = []
    for item in destaques:
        dossie = PERFIS_BASE[item]
        acoes = lista(
            f"<strong>{rotulo}</strong> · {escape(dossie[campo])}"
            for rotulo, campo in (
                ("Seu ritmo", "ritmo"), ("Ponto de atenção", "risco"),
                ("Começar a fazer", "acao_comecar"), ("Parar de fazer", "acao_parar"),
            )
        )
        dossies.append(f'<div class="jm-disc"><h3>{escape(dossie["titulo"])}</h3>'
                       f'<p>{escape(dossie["narrativa"])}</p>{acoes}</div>')
    return ESTILOS + f"""
        <article class="jm-report">
            <h1>Relatório final · Job Matcher</h1>
            <p><strong>Vaga</strong> · {escape(resultado.cargo or "Vaga analisada")}</p>
            <p><strong>Currículo</strong> · {escape(nome_cv)}</p>
            <section><h2>Análise do currículo</h2>
                {lista(itens_cv) if itens_cv else "<p>Consulte as evidências identificadas na comparação com a vaga.</p>"}
            </section>
            <section><h2>Aderência à vaga</h2>
                <p class="jm-nota">{nota}</p>{lista(itens_vaga)}
            </section>
            <section><h2>DISC · Dossiê comportamental</h2>
                {distribuicao}{"".join(dossies)}<p>{escape(escopo)}</p>
            </section>
        </article>
    """


def exibir_relatorio(nome_cv, perfil, resultado, comparacao, disc):
    corpo = montar_relatorio(nome_cv, perfil, resultado, comparacao, disc)
    documento = (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>Relatório final · Job Matcher</title></head><body>{corpo}</body></html>'
    )
    with st.expander("Relatório final", expanded=False):
        st.html(corpo)
        st.download_button("Baixar relatório", documento, "relatorio-job-matcher.html", "text/html",
                           on_click="ignore")
