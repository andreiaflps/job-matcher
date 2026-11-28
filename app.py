import hashlib
import logging
import re
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path

import streamlit as st

import disc_lideranca
from job_matcher import cabecalho_entrada, exibir_diagnostico, nota_aderencia
from relatorio_final import exibir_relatorio
from ui import cartao_secao
from pypdf import PdfReader
from pypdf.errors import PdfReadError


try:
    from ia import (
        ErroAderencia,
        ErroExtracaoCurriculo,
        analisar_curriculo_e_vaga,
        reavaliar_aderencia,
    )
    TEM_IA = True
except ImportError:
    logging.getLogger(__name__).exception("Falha ao importar a integração com Gemini")
    TEM_IA = False

DISC_HABILITADO = False


@st.cache_data(max_entries=128, show_spinner=False)
def diagnosticar_curriculo(texto, descricao, link, api_key):
    """Reutiliza o diagnóstico incluindo as orientações comportamentais da vaga."""
    return analisar_curriculo_e_vaga(texto, descricao, link, api_key, retornar_descricao=True)

st.set_page_config(page_title="Job Matcher", layout="wide", initial_sidebar_state="collapsed")
st.html(Path(__file__).with_name("estilos.css"))

with st.sidebar:
    if DISC_HABILITADO:
        st.header("⚙️ Modo de Teste")
        st.write("Escolha como o Tutor vai gerar o plano no final:")
        modo_geracao = st.radio(
            "Motor do Tutor:",
            ["Regras Fixas (Sem IA)", "Inteligência Artificial (Gemini)", "Comparar os Dois"]
        )
    else:
        st.header("Configuração do Gemini")

    api_key = st.text_input(
        "Gemini API key",
        type="password",
        help="Necessária para analisar currículos ou gerar planos com Gemini. "
        "Também pode ser configurada em GEMINI_API_KEY no arquivo .env.",
    )

def texto_markdown(texto):
    return re.sub(r"([\\`*_{}\[\]<>#+.!|~$&\-])", r"\\\1", " ".join(texto.split()))


def formatar_previa_curriculo(texto):
    titulos = {
        "resumo", "resumo profissional", "perfil profissional", "objetivo",
        "experiência", "experiência profissional", "formação", "formação acadêmica",
        "competências", "competências técnicas", "habilidades", "certificações", "idiomas",
        "summary", "professional summary", "experience", "professional experience",
        "work experience", "education", "skills", "technical skills", "certifications", "languages",
    }
    previa = []
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha.rstrip(":").casefold() in titulos:
            previa.append(f"\n\n#### {texto_markdown(linha)}\n\n")
        elif linha:
            previa.append(f"{texto_markdown(linha)}  \n")
        else:
            previa.append("\n")
    return "".join(previa).strip()


def atualizar_curriculo():
    diagnostico = st.session_state.get("diagnostico")
    pdf = st.session_state.get("arquivo_cv")
    if diagnostico and (pdf is None or sha256_pdf(pdf) != diagnostico["hash"]):
        st.session_state.pop("diagnostico", None)


def sha256_pdf(pdf):
    return hashlib.sha256(pdf.getvalue()).hexdigest()


def abrir_disc_diagnostico():
    disc_lideranca.iniciar()
    st.session_state["rolar_para_disc"] = True


analise = st.session_state.get("diagnostico")
texto_carregado = None
painel_diagnostico = st.container()

if analise is None:
    disc_aberto = st.session_state.get("disc_lideranca_aberto", False)
    painel_diagnostico.html(cabecalho_entrada())
    with st.container(key="entrada_v2"):
        resumo, formulario = st.columns([340, 700], gap="large")
        resumo.html(
            '<aside class="entrada-card"><p class="entrada-eyebrow">Diagnóstico</p>'
            '<h1>Compare seu currículo com a vaga</h1>'
            '<p>Envie seu currículo e informe a vaga para ver a nota de aderência '
            'e os requisitos que você já atende.</p></aside>'
        )
        with resumo, st.container(key="disc_lideranca_cartao"):
            st.html(
                '<span class="disc-lideranca-icone" aria-hidden="true">▦</span>'
                '<h2>Seu perfil de liderança</h2>'
                '<p>Explore suas tendências comportamentais e reflita sobre como você '
                'toma decisões, se comunica e conduz sua equipe.</p>'
            )
            st.button(
                "Iniciar avaliação DISC →", type="primary", width="stretch",
                key="disc_lideranca_iniciar", on_click=disc_lideranca.iniciar,
                disabled=disc_aberto,
            )
        with formulario:
            if disc_aberto:
                disc_lideranca.exibir_avaliacao()
                st.button("← Voltar para currículo e vaga", key="disc_lideranca_voltar",
                          on_click=disc_lideranca.fechar)
            entrada = st.container(key="formulario_v2_oculto" if disc_aberto else "formulario_v2")
else:
    entrada = st.expander("Currículo e vaga")

with entrada:
    if analise is None:
        st.html('<h2 class="entrada-titulo">Currículo e vaga</h2>')
    pdf = st.file_uploader(
        "Anexe seu currículo em PDF", type=["pdf"], key="arquivo_cv", on_change=atualizar_curriculo
    )
    if pdf is not None:
        bytes_cv = pdf.getvalue()
        hash_cv = sha256_pdf(pdf)
        cache = st.session_state.get("texto_pdf")
        if cache is None or cache[0] != hash_cv:
            try:
                leitor = PdfReader(BytesIO(bytes_cv))
                texto = "\n".join(pagina.extract_text() or "" for pagina in leitor.pages)
                erro_pdf = "" if texto.strip() else "Envie um PDF com texto selecionável."
            except PdfReadError:
                texto = ""
                erro_pdf = "Não foi possível ler esse PDF. Selecione outro arquivo."
            cache = (hash_cv, texto, erro_pdf)
            st.session_state["texto_pdf"] = cache
        _, texto_carregado, erro_pdf = cache
        if erro_pdf:
            st.error(erro_pdf)

    if analise and (pdf is None or analise["hash"] != hash_cv):
        st.session_state.pop("diagnostico", None)
        st.rerun()
    if pdf is None:
        st.session_state.pop("texto_pdf", None)

    if texto_carregado:
        with st.expander("Ver currículo"):
            if find_spec("streamlit_pdf") is not None:
                st.pdf(bytes_cv, height=280, alt="Currículo original")
            else:
                with st.container(height=280, border=False):
                    st.markdown(formatar_previa_curriculo(texto_carregado))

    with st.form("vaga_desejada", border=False):
        descricao = st.text_area(
            "Descrição e requisitos da vaga", key="descricao_vaga", height=180
        ).strip()
        link = st.text_input(
            "Link público da vaga (opcional)", key="link_vaga",
            help="Se você colar a descrição, ela será usada na análise.",
        ).strip()
        st.caption("A análise envia ao Gemini o texto do PDF e os dados da vaga.")
        analisar = st.form_submit_button(
            "Analisar com IA", type="primary", disabled=not texto_carregado or not TEM_IA
        )
    if not TEM_IA:
        st.error("A integração com Gemini não pôde ser carregada. Confira o terminal.")
    if analisar and (not analise or analise["vaga"] != (descricao, link)
                     or "competencias_comportamentais" not in analise["perfil"]):
        if not descricao and not link:
            st.error("Cole a descrição e os requisitos ou informe o link público da vaga.")
        else:
            try:
                with st.spinner("Analisando currículo e vaga..."):
                    perfil, resultado, descricao_analisada = diagnosticar_curriculo(
                        texto_carregado.strip(), descricao, link, api_key
                    )
                id_analise = st.session_state.get("id_diagnostico", 0) + 1
                st.session_state["id_diagnostico"] = id_analise
                st.session_state["diagnostico"] = {
                    "id": id_analise, "hash": hash_cv, "vaga": (descricao, link),
                    "descricao_analisada": descricao_analisada,
                    "perfil": perfil, "resultado": resultado, "comparacao": None,
                    "erro": "", "resposta": 0,
                }
                st.rerun()
            except (ErroExtracaoCurriculo, ErroAderencia) as exc:
                st.error(str(exc))

painel_relatorio = st.container(key="painel_relatorio")
st.html(
    '<footer class="job-matcher-footer">'
    'O Job Matcher não participa das decisões de contratação nem se responsabiliza pelo resultado '
    'dos processos seletivos. A ferramenta serve apenas para ajudar você a entender como melhorar '
    'seu posicionamento na busca por um novo emprego.'
    '</footer>'
)

if not analise:
    st.stop()

resultado = analise["resultado"]
chave_componente = f"diagnostico_{analise['id']}"
estado_componente = st.session_state.get(chave_componente, {})
pedido = estado_componente.get("reanalisar")
if isinstance(pedido, dict) and isinstance(pedido.get("curriculo"), str):
    analise["erro"] = ""
    analise["resposta"] += 1
    analise["comparacao"] = None
    complementos_recebidos = pedido.get("complementos", {})
    complementos = {
        indice: texto.strip()
        for indice, item in enumerate(resultado.requisitos)
        if item.status != "atendido"
        and isinstance(texto := complementos_recebidos.get(str(indice)), str)
        and texto.strip()
    } if isinstance(complementos_recebidos, dict) else {}
    try:
        revisado = resultado
        if complementos:
            with st.spinner("Reanalisando currículo…"):
                revisado = reavaliar_aderencia(texto_carregado, resultado, complementos, api_key)
        analise["comparacao"] = {
            "nota": max(nota_aderencia(resultado), nota_aderencia(revisado)),
            "curriculo": pedido["curriculo"],
            "status_requisitos": [item.status for item in revisado.requisitos],
            "evidencias_requisitos": [item.evidencia for item in revisado.requisitos],
            "lacunas_requisitos": [item.lacuna for item in revisado.requisitos],
        }
    except (ErroAderencia, ErroExtracaoCurriculo) as exc:
        analise["erro"] = str(exc)

resultado_disc = disc_lideranca.resultado_concluido()
disc_aberto = st.session_state.get("disc_lideranca_aberto", False)
with painel_diagnostico:
    exibir_diagnostico(
        resultado, pdf.name, texto_carregado, chave=chave_componente, comparacao=analise["comparacao"],
        erro=analise["erro"], resposta=analise["resposta"],
        competencias=analise["perfil"].get("competencias_comportamentais", []),
        disc_concluido=bool(resultado_disc), disc_aberto=disc_aberto,
        abrir_disc=abrir_disc_diagnostico,
    )
    with st.container(key="painel_disc_diagnostico"):
        if resultado_disc:
            disc_lideranca.exibir_resultado(*resultado_disc, no_diagnostico=True)
        elif disc_aberto:
            disc_lideranca.exibir_avaliacao()
            st.button("Voltar ao diagnóstico", key="disc_diagnostico_voltar",
                      on_click=disc_lideranca.fechar)
        if st.session_state.pop("rolar_para_disc", False):
            st.html(
                """<script>
                requestAnimationFrame(() => document.querySelector(".st-key-painel_disc_diagnostico")
                    ?.scrollIntoView({ block: "start" }));
                </script>""",
                unsafe_allow_javascript=True,
            )

perfil_curriculo = analise["perfil"]
texto_cv = texto_carregado
comparacao = analise["comparacao"]

with painel_relatorio:
    if resultado_disc:
        exibir_relatorio(pdf.name, perfil_curriculo, resultado, comparacao, resultado_disc)
    else:
        with st.expander("Relatório final", expanded=False):
            st.write("Conclua a avaliação DISC para reunir os resultados neste relatório.")
            if not disc_aberto:
                st.button("Iniciar ou continuar DISC", key="disc_relatorio_iniciar",
                          on_click=abrir_disc_diagnostico)

if DISC_HABILITADO:
    from disc import PERGUNTAS_DISC, calcular_disc, gerar_dossie_regras
    from ia import gerar_plano_ia

    cargo2 = resultado.cargo.strip() or "Vaga desejada"
    # --- BLOCO 2: PERGUNTAS DE PERFIL (VINDO DO DISC.PY) ---
    st.divider()
    cartao_secao(
        "Estilo e Motivação",
        "Como você age e o que te move",
        "Responda às 12 situações abaixo pensando na sua reação mais natural no trabalho.",
    )
    respostas_disc = {}
    for item in PERGUNTAS_DISC:
        opcoes_dict = item["opcoes"]
        escolha = st.radio(
            item["pergunta"],
            options=list(opcoes_dict.keys()),
            format_func=lambda k, d=opcoes_dict: d[k],
            index=None,
            key=f"pergunta_{item['id']}"
        )
        if escolha is None:
            st.stop()
        respostas_disc[item["id"]] = escolha
    st.divider()
    ancora_escolha = st.radio(
        "13. O que você mais valoriza no seu sucesso profissional?",
        options=["GERENCIAL", "TECNICA", "AUTONOMIA", "SEGURANCA"],
        format_func=lambda k: {
            "GERENCIAL": "Liderar equipes e crescer na hierarquia.",
            "TECNICA": "Ser reconhecido como especialista na minha área.",
            "AUTONOMIA": "Ter liberdade de horários e projetos.",
            "SEGURANCA": "Ter estabilidade financeira e previsibilidade."
        }[k],
        index=None,
        key="ancora_final"
    )
    if ancora_escolha is None:
        st.stop()
    # --- BLOCO 3: RESULTADO FINAL ---
    if st.button("Gerar meu Plano de Carreira", type="primary"):
        primario, secundario, percentuais = calcular_disc(respostas_disc)

        pacote_dados = {
            "cargo_atual": perfil_curriculo.get("cargo_atual") or "Não identificado",
            "cargo_desejado": cargo2,
            "experiencia": perfil_curriculo.get("experiencia"),
            "formacao": perfil_curriculo.get("formacao"),
            "curso": perfil_curriculo.get("curso"),
            "habilidades": perfil_curriculo.get("habilidades"),
            "disc_primario": primario,
            "disc_secundario": secundario,
            "percentuais": percentuais,
            "ancora": ancora_escolha,
            "curriculo_texto": comparacao["curriculo"] if comparacao else texto_cv,
        }

        traco_secundario = secundario or "sem traço secundário"
        st.success(
            f"Seu perfil principal é **{primario}** "
            f"(com traço secundário **{traco_secundario}**)."
        )

        if modo_geracao == "Regras Fixas (Sem IA)":
            texto_regras = gerar_dossie_regras(pacote_dados)
            st.markdown(f'<div class="destaque-laranja">\n\n{texto_regras}\n\n</div>', unsafe_allow_html=True)

        elif modo_geracao == "Inteligência Artificial (Gemini)":
            if TEM_IA:
                with st.spinner("A IA está escrevendo seu plano..."):
                    texto_ia = gerar_plano_ia(pacote_dados, api_key)
                    st.markdown(f'<div class="destaque-laranja">\n\n{texto_ia}\n\n</div>', unsafe_allow_html=True)
            else:
                st.warning("Configure a função `gerar_plano_ia` no arquivo `ia.py` para usar este modo.")

        else:
            col_esq, col_dir = st.columns(2)
            with col_esq:
                texto_regras = gerar_dossie_regras(pacote_dados)
                st.markdown(f'<div class="destaque-laranja">\n\n{texto_regras}\n\n</div>', unsafe_allow_html=True)
            with col_dir:
                if TEM_IA:
                    with st.spinner("Gerando plano com IA..."):
                        texto_ia = gerar_plano_ia(pacote_dados, api_key)
                        st.markdown(f'<div class="destaque-laranja">\n\n{texto_ia}\n\n</div>', unsafe_allow_html=True)
                else:
                    st.warning("Configure o arquivo `ia.py` para comparar.")
