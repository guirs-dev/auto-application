import os
import re
import time
import json

## variaveis de ambiente
from dotenv import load_dotenv
from pathlib import Path

# GEMINI
from google import genai
from google.genai import types

#GERAR PDF pelo HTML
#from weasyprint import HTML

#Classe
from pydantic import BaseModel

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("A variável de ambiente GEMINI_API_KEY não foi encontrada.")

BASE_DIR = Path(__file__).resolve().parent.parent
RES_DIR = BASE_DIR / "res"
RES_DIR.mkdir(exist_ok=True)


gemini_client = genai.Client(api_key=API_KEY)
def _chamar_gemini(prompt: str, model: str = "gemini-3.6-flash", json_mode: bool = False) -> str:
    if not gemini_client:
        raise ValueError("Chave GEMINI_API_KEY não encontrada no .env")

    config_args = {"temperature": 0.1}
    if json_mode:
        config_args["response_mime_type"] = "application/json"

    response = gemini_client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(**config_args),
    )

    texto = ""
    if getattr(response, "text", None):
        texto = response.text
    elif response.candidates and response.candidates[0].content and response.candidates[0].content.parts:
        texto = "".join(
            part.text for part in response.candidates[0].content.parts if getattr(part, "text", None)
        )

    texto = texto.strip()
    if not texto:
        raise RuntimeError(f"Modelo {model} retornou resposta vazia.")
    return texto

def _gerar_com_fallback(prompt: str, json_mode: bool = False) -> str:
    provedores = [
        {"nome": "Gemini 3.5 Flash Lite (Backup)", "func": lambda: _chamar_gemini(prompt, "gemini-3.5-flash-lite", json_mode)},
        {"nome": "Gemini 3.1 Flash Lite (Backup)", "func": lambda: _chamar_gemini(prompt, "gemini-3.1-flash-lite", json_mode)},
        {"nome": "Gemini 3.6 Flash", "func": lambda: _chamar_gemini(prompt, "gemini-3.6-flash", json_mode)},
    ]

    for p in provedores:
        try:
            print(f"🔄 Gerando via {p['nome']}...")
            resultado = p["func"]()
            if resultado and resultado.strip():
                print(f"✅ Sucesso via {p['nome']}!")
                return resultado
        except Exception as err:
            print(f"⚠️ Falha no {p['nome']}: {err}")
            time.sleep(1)

    raise RuntimeError("❌ Todos os provedores de IA falharam ou estão fora do ar.")

def analyze(vaga):
    pass    


PERFIL_BASE = """



Nome: Guilherme Souza da Rocha
Idade: 20 anos
Local: São Paulo, SP
Educação: Bacharelado em Ciência da Computação - Universidade Paulista (UNIP) - Cursando o 4º semestre.
Experiência Anterior: Estágio em Suporte Técnico e Infraestrutura de TI na HBB Serviços (Set/2025 a Nov/2026).
Hard Skills: Linux (Debian/Arch/Ubuntu), Docker, Ansible, SQL, Python, C, Git, Deploy.
Resumo: Desenvolvedor focado em C, Python com forte base em infraestrutura Linux e conteinerização.
mail: rsguilherme619@gmail.com
linkedin: https://www.linkedin.com/in/guilherme-souza-389b772a7/
github: github.com/gsrPvP

Descrever abaixo como ação realizada e o que agregou, ex: Automatizei formatação das máquinas, criando padronização e reduzindo tempo de configuração de máquinas.

Automações: 
    automação de configuração e formatação das maquinas com Fog
    automação do cadastro de novos colaboradores usando Python e API do Google

Projeto Pessoal:
    Media-Center, reprodutor de filmes e videos feito em c com front em python

"""

CSS_MINIMALISTA = """
<style>
  @page {
    size: A4;
    margin: 18mm;
  }
  body {
    font-family: Arial, Helvetica, sans-serif;
    color: #111111;
    line-height: 1.45;
    font-size: 10pt;
  }
  h1 {
    font-size: 18pt;
    text-transform: uppercase;
    margin: 0 0 2pt 0;
    color: #000000;
    letter-spacing: 0.5px;
  }
  .contato {
    font-size: 9.5pt;
    color: #444444;
    margin-bottom: 12pt;
    border-bottom: 1.5pt solid #222;
    padding-bottom: 6pt;
  }
  h2 {
    font-size: 11pt;
    text-transform: uppercase;
    border-bottom: 1px solid #ccc;
    margin-top: 14pt;
    margin-bottom: 6pt;
    padding-bottom: 2pt;
    color: #222222;
  }
  p {
    margin: 0 0 4pt 0;
  }
  ul {
    padding-left: 14pt;
    margin: 4pt 0 8pt 0;
  }
  li {
    margin-bottom: 3pt;
  }
  strong {
    color: #000000;
  }
</style>
"""

def gerar_curriculo_html(descricao_vaga):
    print("[*] Enviando perfil e vaga para o Gemini analisar e montar o currículo...")
    
    prompt = f"""
    Você é um Tech Recruiter sênior e especialista em montagem de currículos.
    O seu objetivo é criar um currículo em formato HTML/CSS de página única (A4), altamente profissional, clean e moderno, 
    que conecte as habilidades do candidato estritamente aos requisitos da seguinte vaga:
    
    DESCRIÇÃO DA VAGA:
    {descricao_vaga}
    
    PERFIL DO CANDIDATO:
    {PERFIL_BASE}

    CSS
    {CSS_MINIMALISTA}
    
    REGRAS RÍGIDAS:
    1. Retorne APENAS o código HTML completo e válido. Nada de markdown, nada de ```html ou ``` no final.
    2. Não invente NENHUMA experiência ou habilidade que não esteja no Perfil do Candidato.
    3. Destaque no resumo e nas experiências as palavras-chave que dão "match" com a vaga (ex: se a vaga pede C#, destaque a manutenção do legado C# na HBB Serviços).
    4. O design CSS deve ser embutido na tag <style>, utilizando fontes sem serifa (como Arial ou Roboto), margens limpas para PDF, fundo branco, e hierarquia clara (Nome grande, seções separadas por linhas discretas).
    5. O currículo deve estar em Português do Brasil.
    """

    response = _gerar_com_fallback(prompt=prompt)
    html_puro = response.strip()
    
    # Limpeza de blocos markdown caso o Gemini teime em mandar
    html_puro = re.sub(r'^```html\n?', '', html_puro, flags=re.IGNORECASE)
    html_puro = re.sub(r'^```\n?', '', html_puro)
    html_puro = re.sub(r'\n?```$', '', html_puro)
    
    return html_puro

def compilar_pdf(html_content, arquivo_saida):
    print("[*] Compilando HTML para PDF usando WeasyPrint...")
    caminho_pdf = RES_DIR / arquivo_saida
    HTML(string=html_content).write_pdf(target=str(caminho_pdf))
    print(f"[+] Currículo gerado com sucesso: {caminho_pdf}")
    return caminho_pdf

class AnaliseVaga(BaseModel):
    compativel: bool
    nota: int
    justificativa: str
def analisar_vaga(descricao: str) -> dict:
    print("[*] Pedindo para a IA analisar a vaga...")

    prompt = f"""
    Você é um Tech Recruiter rigoroso. Analise a vaga abaixo e compare com o Perfil do candidato.

    PERFIL DO CANDIDATO:
    {PERFIL_BASE}

    DESCRIÇÃO DA VAGA:
    {descricao}

    CRITÉRIOS:
    - Se a vaga for Pleno/Sênior ou exigir 3+ anos de experiência, a nota deve ser baixa (menor que 60) e compativel=false.
    - Se a vaga for para Júnior, Estágio ou Trainee em Python, C, C++, Linux, Suporte ou Infraestrutura/DevOps, a nota deve ser alta.
    - Valorize o background em Linux, Docker, Ansible e automação do candidato, mesmo que a vaga seja para desenvolvedor.
    - Extraia em "contato" o e-mail, formulário ou link exato para candidatura presente na descrição.

    Responda EXCLUSIVAMENTE com um objeto JSON válido contendo exatamente estas 4 chaves:
    {{
      "compativel": true ou false,
      "nota": inteiro de 0 a 100,
      "contato": "link ou email de candidatura",
      "justificativa": "resumo curto do motivo da nota"
    }}
    """

    try:
        texto_puro = _gerar_com_fallback(prompt=prompt, json_mode=True)
        match = re.search(r"\{.*\}", texto_puro, flags=re.DOTALL)
        if not match:
            raise ValueError(f"JSON não encontrado. Retorno bruto: {texto_puro!r}")
        return json.loads(match.group(0))
    except Exception as e:
        print(f"[-] Falha ao analisar vaga: {e}")
        return {
            "compativel": False,
            "nota": 0,
            "contato": "",
            "justificativa": f"Erro na análise da IA: {e}",
        }
    # texto_puro = response.text if hasattr(response, 'text') else response

    # texto_puro = texto_puro.replace('```json', '').replace('```', '').strip()

    # try:
    #     dados = json.loads(texto_puro)
    #     return dados
    # except json.JSONDecodeError as e:
    #     print(f"[-] Erro ao converter JSON da IA. Retorno bruto: {texto_puro}")
    #     # Retorna um dicionário padrão para o código não quebrar e ir para a próxima vaga
    #     return {"compativel": False, "nota": 0, "justificativa": "Erro na formatação da IA."}


def responder_perguntas():
    pass