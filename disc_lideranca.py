import json
from html import escape
from pathlib import Path
from random import sample

import streamlit as st

from disc import PERFIS_BASE

BANCO = Path(__file__).with_name("Banco_DISC_Lideranca_Job_Matcher (1).json")
TOTAL_PERGUNTAS = 10


def calcular_resultado(banco, respostas):
    pontos = dict.fromkeys(banco["dimensions"], 0)
    for pergunta in banco["questions"]:
        alternativa = next(
            (opcao for opcao in pergunta["options"] if opcao["id"] == respostas.get(pergunta["id"])),
            None,
        )
        if alternativa is None:
            raise ValueError("Responda a todas as perguntas antes de ver o resultado.")
        pontos[alternativa["dimension"]] += alternativa["points"]
    maior = max(pontos.values())
    return pontos, [dimensao for dimensao, valor in pontos.items() if valor == maior]


def resultado_concluido():
    ids = st.session_state.get("disc_lideranca_perguntas")
    if not ids or st.session_state.get("disc_lideranca_indice") != len(ids):
        return None
    try:
        banco = json.loads(BANCO.read_text(encoding="utf-8-sig"))
        selecionadas = [item for item in banco["questions"] if item["id"] in ids]
        if len(selecionadas) != len(ids):
            return None
        pontos, destaques = calcular_resultado(
            {**banco, "questions": selecionadas}, st.session_state["disc_lideranca_respostas"]
        )
    except (OSError, ValueError, KeyError):
        return None
    return banco["dimensions"], pontos, destaques, banco["scope"]


def iniciar():
    st.session_state["disc_lideranca_aberto"] = True
    st.session_state.setdefault("disc_lideranca_respostas", {})
    st.session_state.setdefault("disc_lideranca_indice", 0)


def fechar():
    st.session_state["disc_lideranca_aberto"] = False


def reiniciar():
    st.session_state["disc_lideranca_aberto"] = True
    st.session_state["disc_lideranca_respostas"] = {}
    st.session_state["disc_lideranca_indice"] = 0
    st.session_state["disc_lideranca_novo_sorteio"] = True


def salvar_resposta(pergunta_id, chave):
    st.session_state["disc_lideranca_respostas"][pergunta_id] = st.session_state[chave]


def ir_para(indice):
    st.session_state["disc_lideranca_indice"] = indice


def exibir_resultado(dimensoes, pontos, destaques, escopo, *, no_diagnostico=False):
    total = sum(pontos.values())
    maior = pontos[destaques[0]]
    nomes = " e ".join(escape(dimensoes[item]["label"]) for item in destaques)
    rotulo = "Dimensões mais frequentes" if len(destaques) > 1 else "Dimensão mais frequente"
    descricao = " ".join(escape(dimensoes[item]["description"]) for item in destaques)
    linhas = "".join(
        f'<div class="disc-row"><strong>{escape(dimensoes[item]["label"])}</strong>'
        f'<span>{valor} · {valor / total:.0%}</span>'
        f'<div class="disc-track" aria-hidden="true"><span style="width:{valor / total:.0%}"></span></div></div>'
        for item, valor in pontos.items()
    )
    reflexoes = "".join(
        f'<p><strong>{escape(dimensao["label"])}.</strong> {escape(dimensao["reflection"])}</p>'
        for dimensao in dimensoes.values()
    )
    praticas = []
    for item in destaques:
        perfil = PERFIS_BASE[item]
        titulo = f'<h3>{escape(perfil["titulo"])}</h3>' if len(destaques) > 1 else ""
        praticas.append(f"""
            {titulo}
            <div class="disc-tip"><h3>Seu ritmo</h3><p>{escape(perfil["ritmo"])}</p></div>
            <div class="disc-tip"><h3>Ponto de atenção</h3><p>{escape(perfil["risco"])}</p></div>
            <div class="disc-tip"><h3>Experimente na próxima reunião</h3>
                <p>{escape(perfil["acao_comecar"])} {escape(perfil["acao_parar"])}</p>
            </div>
        """)

    titulo = "DISC - Perfil comportamental" if no_diagnostico else "Resultado da avaliação DISC"
    cabecalho = "" if no_diagnostico else '<header class="disc-result-header">Job Matcher <span>· Perfil de liderança</span></header>'
    with st.container(key="disc_resultado"):
        st.html(f"""
        {cabecalho}
        <article class="disc-result-body">
            <h1>{titulo}</h1>
            <section class="disc-hero" aria-labelledby="disc-perfil">
                <div><small>{rotulo}</small><h2 id="disc-perfil">{nomes}</h2><p>{descricao}</p></div>
                <div class="disc-score">{maior / total:.0%}<small>{maior} de {total} respostas</small></div>
            </section>
            <div class="disc-grid">
                <section class="disc-card"><h2>Distribuição das respostas</h2>
                    {linhas}
                    <p class="disc-muted">Percentuais calculados sobre as {total} respostas.</p>
                    <details><summary>Ver perguntas para reflexão</summary>{reflexoes}</details>
                </section>
                <section class="disc-card" aria-label="Dossiê comportamental"><h2>Na prática</h2>
                    {"".join(praticas)}
                </section>
            </div>
        </article>
        """)
        with st.container(key="disc_resultado_rodape", horizontal=True, vertical_alignment="center",
                          horizontal_alignment="distribute"):
            st.html(f'<p class="disc-muted">{escape(escopo)}</p>', width=570)
            st.button("Refazer avaliação", key="disc_lideranca_refazer", on_click=reiniciar)


def exibir_avaliacao():
    try:
        banco = json.loads(BANCO.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        st.error("Não foi possível carregar o banco de perguntas DISC.")
        return

    ids = st.session_state.get("disc_lideranca_perguntas")
    novo_sorteio = st.session_state.pop("disc_lideranca_novo_sorteio", False)
    if ids is None or novo_sorteio:
        ids_anteriores = set(ids or ())
        ids_disponiveis = [pergunta["id"] for pergunta in banco["questions"]]
        if len(set(ids_disponiveis)) < TOTAL_PERGUNTAS:
            st.error("O banco DISC precisa de pelo menos 10 perguntas distintas.")
            return
        ids_disponiveis = list(dict.fromkeys(ids_disponiveis))
        ids = sample(ids_disponiveis, TOTAL_PERGUNTAS)
        while len(ids_disponiveis) > TOTAL_PERGUNTAS and set(ids) == ids_anteriores:
            ids = sample(ids_disponiveis, TOTAL_PERGUNTAS)
        st.session_state["disc_lideranca_perguntas"] = ids
        st.session_state["disc_lideranca_respostas"] = {}
        st.session_state["disc_lideranca_indice"] = 0

    perguntas_por_id = {pergunta["id"]: pergunta for pergunta in banco["questions"]}
    perguntas = [perguntas_por_id[item] for item in ids]
    respostas = st.session_state["disc_lideranca_respostas"]
    indice = st.session_state["disc_lideranca_indice"]
    total = len(perguntas)
    if indice == total:
        pontos, destaques = calcular_resultado({**banco, "questions": perguntas}, respostas)
        exibir_resultado(banco["dimensions"], pontos, destaques, banco["scope"])
        return

    pergunta = perguntas[indice]
    st.subheader("Avaliação DISC")
    st.caption(banco["scope"])
    st.write(banco["instructions"])
    st.progress(len(respostas) / total, text=f"Pergunta {indice + 1} de {total} · {pergunta['topic']}")
    opcoes = {item["id"]: item["text"] for item in pergunta["options"]}
    chave = f"_disc_lideranca_alternativa_{pergunta['id']}"
    st.session_state[chave] = respostas.get(pergunta["id"])
    with st.container(key="disc_lideranca_opcoes"):
        resposta = st.radio(
            pergunta["prompt"], list(opcoes), index=None, format_func=opcoes.__getitem__,
            key=chave, on_change=salvar_resposta, args=(pergunta["id"], chave),
        )
    with st.container(horizontal=True):
        st.button("Anterior", key="disc_lideranca_anterior", disabled=indice == 0,
                  on_click=ir_para, args=(indice - 1,))
        st.button("Ver resultado" if indice + 1 == total else "Próxima",
                  key="disc_lideranca_proxima", type="primary",
                  disabled=resposta is None or (indice + 1 == total and len(respostas) != total),
                  on_click=ir_para, args=(indice + 1,))
