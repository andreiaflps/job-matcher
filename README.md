# Job Matcher

O **Job Matcher** é uma aplicação web em Streamlit que compara um currículo em PDF com uma descrição ou link de vaga e apresenta uma análise estruturada de aderência. A aplicação usa o Google Gemini para extrair dados profissionais, classificar requisitos da vaga e sugerir competências para preparar entrevistas.

Também inclui uma avaliação DISC com 10 perguntas sorteadas, um perfil comportamental, orientações práticas e um relatório final que pode ser visualizado na tela ou baixado em HTML.

## Principais recursos

- Upload de currículo em formato PDF com extração de texto.
- Informações da vaga por descrição textual ou link público.
- Extração automática de dados profissionais do currículo.
- Comparação por requisito obrigatório e desejável.
- Pontuação de aderência:
  - **Atendido:** 100% do requisito demonstrado.
  - **Parcial:** parte do requisito demonstrada.
  - **Sem evidência:** não foi possível confirmar no currículo.
- Revisão guiada de requisitos em aberto.
- Geração de sugestões para atualizar o currículo.
- Download do currículo atualizado como documento `.docx`.
- Avaliação DISC com perguntas aleatórias e análise das dimensões predominantes.
- Relatório final em HTML com currículo, aderência, perfil DISC e orientações.

## Tecnologias

- Python
- Streamlit
- Google Gemini API
- Pydantic
- pypdf
- python-dotenv

## Estrutura do projeto

```text
job-matcher/
├── app.py                              # Entrada da aplicação Streamlit
├── ia.py                               # Integração com Gemini e modelos de dados
├── job_matcher.py                      # Componente de diagnóstico e revisão guiada
├── job_matcher.js                      # Interações do componente de aderência
├── job_matcher.css                     # Estilos do componente de aderência
├── disc_lideranca.py                   # Avaliação DISC e apresentação do perfil
├── disc.py                            # Dados auxiliares e regras DISC
├── relatorio_final.py                  # Montagem e download do relatório
├── ui.py                               # Componentes e carregamento de estilos
├── estilos.css                         # Estilos gerais da interface
├── Banco_DISC_Lideranca_Job_Matcher (1).json
├── .streamlit/config.toml              # Tema e configuração da interface
├── requirements.txt
└── README.md
```

Arquivos opcionais ou legados podem existir na raiz do repositório e não são usados pelo fluxo principal.

## Pré-requisitos

- Windows
- Python 3.11 ou superior
- Uma chave da API Google Gemini

## Instalação no Windows

1. Clone o repositório e acesse a pasta do projeto:

```powershell
git clone <URL_DO_REPOSITORIO>
cd job-matcher
```

2. Crie e ative um ambiente virtual:

```powershell
py -3 -m venv venv
.\venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear a ativação, execute:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

3. Instale as dependências:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configuração da API Gemini

Crie um arquivo `.env` na raiz do projeto:

```dotenv
GEMINI_API_KEY=sua_chave_aqui
```

Também é possível informar a chave diretamente na barra lateral da aplicação.

> Não adicione a chave real ao repositório nem compartilhe o arquivo `.env`. A variável é carregada por `python-dotenv`.

## Executando a aplicação

Com o ambiente virtual ativo:

```powershell
streamlit run app.py
```

Por padrão, o Streamlit exibirá o endereço local da aplicação no terminal, normalmente:

```text
http://localhost:8501
```

## Como usar

1. Abra a aplicação no navegador.
2. Informe a chave Gemini na barra lateral ou pelo arquivo `.env`.
3. Anexe o currículo em PDF.
4. Cole a descrição da vaga e, opcionalmente, informe o link público.
5. Clique em **Analisar com IA**.
6. Revise a nota e os requisitos classificados como:
   - atendidos;
   - parciais;
   - sem evidência.
7. Responda às perguntas guiadas sobre experiências concretas para reavaliar requisitos em aberto.
8. Opcionalmente, conclua a avaliação DISC.
9. Consulte ou baixe o relatório final em HTML.

O PDF do currículo precisa conter texto selecionável. Currículos compostos apenas por imagens ou capturas de tela podem não ser processados corretamente.

## Modelo e comportamento da IA

A integração usa o modelo definido em `ia.py` e solicita respostas estruturadas com Pydantic/JSON quando apropriado. Quando um link é informado sem descrição, a aplicação tenta recuperar o anúncio público para extraí-lo.

A análise não substitui uma avaliação profissional de recrutamento. Resultados podem conter erros, interpretações incompletas ou lacunas. Os dados enviados à API incluem o texto extraído do currículo e a descrição da vaga.

## Relatório e privacidade

O relatório final reúne:

- dados profissionais extraídos;
- requisitos e evidências;
- nota inicial e nota reavaliada;
- perfil DISC;
- distribuição das dimensões;
- orientações práticas.

O conteúdo pode ser baixado como um arquivo HTML. O currículo original e os dados da vaga são processados temporariamente pela aplicação e pela API Gemini configurada pelo projeto.

## Solução de problemas

### A chave Gemini não foi reconhecida

- Confirme a variável `GEMINI_API_KEY` no `.env`.
- Reinicie o Streamlit após alterar o `.env`.
- Verifique se a chave informada na barra lateral está preenchida.

### O PDF não contém texto legível

- Utilize uma versão com texto selecionável.
- Evite PDFs formados apenas por imagens.
- Se necessário, gere um novo PDF a partir de um documento editável.

### O link da vaga não pode ser lido

- Cole a descrição completa da vaga no campo correspondente.
- Confirme que o link é público e começa com `http://` ou `https://`.
- Alguns sites bloqueiam leitura automatizada.

### A aplicação não inicializa

- Confirme que o ambiente virtual está ativado.
- Reinstale as dependências:

```powershell
python -m pip install -r requirements.txt
```

- Execute o comando a partir da raiz do projeto.