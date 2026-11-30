import html
import time
from ai_core import analisar_vaga
from telegram_bot import enviar_notificacao
from searcher import access_github_repo
from reddit_scrapper import buscar_vagas_reddit
from database import inicializar_db, vaga_ja_processada, registrar_vaga


def coletar_todas_vagas() -> list[dict]:
    vagas = []

    try:
        vagas_gh = access_github_repo()
        print(f"[+] GitHub: {len(vagas_gh)} vagas coletadas.")
        vagas.extend(vagas_gh)
    except Exception as e:
        print(f"[-] Erro no coletor do GitHub: {e}")

    try:
        vagas_rd = buscar_vagas_reddit(headless=True)
        print(f"[+] Reddit: {len(vagas_rd)} vagas coletadas.")
        vagas.extend(vagas_rd)
    except Exception as e:
        print(f"[-] Erro no coletor do Reddit: {e}")

    return vagas


def executar_pipeline():
    inicializar_db()
    vagas = coletar_todas_vagas()

    novas = [v for v in vagas if not vaga_ja_processada(v["id"])]
    print(f"[*] Total coletado: {len(vagas)} | Novas para analisar: {len(novas)}")

    for vaga in novas:
        texto_vaga = f"Fonte: {vaga.get('fonte', '')}\nTítulo: {vaga['titulo']}\n\n{vaga['descricao']}"
        analise = analisar_vaga(texto_vaga)

        nota = int(analise.get("nota", 0))
        compativel = bool(analise.get("compativel", False))

        # Salva no SQLite antes/depois para nunca reprocessar a mesma vaga
        registrar_vaga(vaga, nota, compativel)

        if compativel and nota >= 70:
            fonte_segura = html.escape(vaga.get("fonte", "Web"))
            titulo_seguro = html.escape(vaga["titulo"])
            contato_seguro = html.escape(analise.get("contato") or "Ver no link")
            justificativa_segura = html.escape(analise.get("justificativa") or "")
            link_vaga = vaga.get("url") or vaga.get("link")

            texto_alerta = (
                f"🚀 <b>NOVA VAGA IDEAL ({nota}%)</b>\n"
                f"📌 <b>Fonte:</b> {fonte_segura}\n\n"
                f"<b>Vaga:</b> {titulo_seguro}\n"
                f"<b>Contato:</b> {contato_seguro}\n"
                f"<b>Análise:</b> {justificativa_segura}\n\n"
                f"<a href='{link_vaga}'>Abrir Vaga Original</a>"
            )

            enviar_notificacao(texto_alerta)
            print(f"[+] Alerta enviado: {vaga['titulo']} ({nota}%)")
        else:
            print(f"[-] Descartada ({nota}%): {vaga['titulo']}")

        # Pausa curta para evitar rate limit (429) da Gemini API
        time.sleep(2)


if __name__ == "__main__":
    executar_pipeline()