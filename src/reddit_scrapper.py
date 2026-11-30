import re
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright
from datetime import datetime, timezone, timedelta

BASE_DIR = Path(__file__).resolve().parent.parent
RES_DIR = BASE_DIR / "res"
RES_DIR.mkdir(exist_ok=True)

PERFIL_REDDIT_DIR = RES_DIR / "perfil_reddit"
SCREENSHOT_FILE = RES_DIR / "debug_reddit.png"

REDDIT_SEARCHES = {
    "brdev": "vaga OR júnior OR estágio OR python OR linux OR infra",
    "empregos": "python OR linux OR desenvolvedor OR suporte OR TI OR estágio",
    "RemoteJobs": "python OR linux OR devops OR backend OR junior",
}

INTENT_VAGA = re.compile(
    r"(vaga|contrata|contrata[çc][ãa]o|oportunidade|hiring|opening|j[úu]nior|jr\b|est[áa]gio|trainee)",
    re.IGNORECASE,
)

TECH_KEYWORDS = re.compile(
    r"(python|linux|devops|infra|suporte|backend|back-end|software|developer|desenvolvedor|sysadmin|cloud|docker|c#|c\+\+|ti\b)",
    re.IGNORECASE,
)

BLOQUEAR_TITULO = re.compile(
    r"(\?$|s[êe]nior|senior|sr\b|tech lead|manager|architect|arquiteto|staff|principal|desabafo|sal[áa]rio|quanto ganha|ajuda|d[úu]vida|looking for|for hire|procuro|busco vaga|fiz um|criei um|cad[êe])",
    re.IGNORECASE,
)


def buscar_vagas_reddit(headless: bool = True) -> list[dict]:
    vagas_filtradas = []
    ids_vistos = set()

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PERFIL_REDDIT_DIR),
            headless=headless,
            args=["--disable-blink-features=AutomationControlled"],
            viewport={"width": 1366, "height": 768},
        )
        page = context.pages[0] if context.pages else context.new_page()

        try:
            for sub, query in REDDIT_SEARCHES.items():
                q_encoded = quote(query)
                url = f"https://www.reddit.com/r/{sub}/new/"
                print(f"[*] Acedendo a: {url}")
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(2000)

                for _ in range(4):
                    page.evaluate("""
                        () => {
                            const posts = document.querySelectorAll('shreddit-post');
                            if (posts.length > 0) {
                                posts[posts.length - 1].scrollIntoView({ behavior: 'smooth', block: 'end' });
                            }
                        }
                    """)
                    page.wait_for_timeout(1500)

                posts = page.evaluate("""
                    () => {
                        return Array.from(document.querySelectorAll('shreddit-post')).map(el => {
                            const bodyEl = el.querySelector('[slot="text-body"]');
                            const descricao = bodyEl ? bodyEl.innerText.trim() : (el.innerText || '').trim();
                            return {
                                id: el.getAttribute('id') || '',
                                titulo: el.getAttribute('post-title') || '',
                                url: el.getAttribute('permalink') || '',
                                descricao: descricao
                            };
                        });
                    }
                """)

                print(f"   [*] Links brutos encontrados em r/{sub}: {len(posts)}")

                limite_dias = datetime.now(timezone.utc) - timedelta(days=30)

                for post in posts:
                    post_id = post["id"]
                    titulo = post["titulo"]
                    descricao = post["descricao"]
                    criado_em = post.get("criado_em", "")

                    if not post_id or post_id in ids_vistos:
                        continue

                    # 1. Descarta posts com mais de 14 dias
                    if criado_em:
                        try:
                            dt_post = datetime.fromisoformat(criado_em.replace("Z", "+00:00"))
                            if dt_post < limite_dias:
                                continue
                        except ValueError:
                            pass

                    # 2. Exija apenas TECH_KEYWORDS no texto completo + barra títulos de discussão/sênior:
                    texto_completo = f"{titulo} {descricao}"
                    if not TECH_KEYWORDS.search(texto_completo):
                        continue
                    if BLOQUEAR_TITULO.search(titulo):
                        continue

            return vagas_filtradas

        except Exception as e:
            page.screenshot(path=str(SCREENSHOT_FILE))
            print(f"\n[-] Erro durante a busca no Reddit: {e}")
            return []

        finally:
            context.close()


if __name__ == "__main__":
    vagas = buscar_vagas_reddit(headless=True)
    print(f"[+] Total de vagas coletadas na busca: {len(vagas)}")
    for v in vagas:
        print(f"• [{v['fonte']}] {v['titulo']} -> {v['url']}")