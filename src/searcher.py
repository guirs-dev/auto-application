import re
import time
import requests

## salvar repos com issues como vagas
## acessar os issues, salvar issue no db com algum marcador
## analisar com a IA
##

GIT_REPOS = [
    "backend-br/vagas",
    "DevOps-Brasil/Vagas",
    "frontendbr/vagas"
]

REDDIT_PAGES = [
    "brdev",
    "forhire",
    "empregos"
]



IGNORAR_LABELS = {"⚠️ Avisos","Avisos" , "link-quebrado", "Alocado", "Stale"}
BLOQUEAR_NIVEL = {"Sênior", "Tech Lead", "Especialista"}

git_headers = {
    "Accept": "application/vnd.github+json",
}

reddit_headers = {
    "User-Agent": "linux:auto-application-monitor:v1.0 (by /u/jurek_dev)"
}

pullpush_headers = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
}

KEYWORDS_VAGA = re.compile(
    r"(vaga|contrata|oportunidade|hiring|j[úu]nior|jr\b|est[áa]gio|trainee|python|linux|infra|suporte|devops|remoto)",
    re.IGNORECASE,
)

BLOQUEAR_TITULO = re.compile(
    r"(s[êe]nior|senior|sr\b|tech lead|manager|desabafo|sal[áa]rio|quanto ganha)",
    re.IGNORECASE,
)


def filter_item(item: dict) -> bool:
    labels = {l["name"] for l in item.get("labels", [])}
    title = item["title"].lower()
    if labels & IGNORAR_LABELS:
        return False
    if (labels & BLOQUEAR_NIVEL) and not ({"Júnior", "Estágio"} & labels):
        return False
    if any(k in title for k in ("sênior", "sr", "senior", "tech lead", "manager")):
        return False

    ## retorna verdadeiro apenas se for junior ou estágio
    return True

def access_reddit() -> list[dict]:
    vagas_filtradas = []

    for sub in REDDIT_PAGES:
        url = "https://api.pullpush.io/reddit/search/submission/"
        params = {
            "subreddit": sub,
            "size": 25,
            "sort": "desc",
            "sort_type": "created_utc",
            "q" : "vaga|júnior|estágio|python|linux|c"
        }

        for tentativa in range(2):
            try:
                resp = requests.get(url, headers=pullpush_headers, params=params, timeout=15)
                if resp.status_code == 429:
                    time.sleep(5)
                    continue
                resp.raise_for_status()
                posts_brutos = resp.json().get("data", [])
                print(f"[*] r/{sub}: {len(posts_brutos)} posts recebidos da API")

                for post in resp.json().get("data", []):
                    titulo = post.get("title", "")
                    descricao = post.get("selftext", "")
                    print(f"Titulo: {titulo}\n Descrição: {descricao}")

                    if len(descricao.strip()) < 60 or descricao in ("[removed]", "[deleted]"):
                        continue
                    if not KEYWORDS_VAGA.search(titulo) or BLOQUEAR_TITULO.search(titulo):
                        continue

                    permalink = post.get("permalink", "")
                    link = f"https://www.reddit.com{permalink}" if permalink else post.get("url", "")

                    vagas_filtradas.append({
                        "id": f"rd_{post['id']}",
                        "fonte": f"r/{sub}",
                        "titulo": titulo,
                        "descricao": descricao,
                        "url": link,
                    })
                break

            except Exception as e:
                print(f"[-] Erro ao consultar r/{sub}: {e}")
                break

        time.sleep(3)

    return vagas_filtradas


def access_github_repo() -> list[dict]:
    vagas_filtradas = []

    for repo in GIT_REPOS:
        url = f"https://api.github.com/repos/{repo}/issues"
        params = {"state": "open", "per_page": 20, "sort": "created", "direction": "desc"}
        resp = requests.get(url,headers=git_headers,params=params,timeout=15)

        for item in resp.json():
            if "pull_request" in item:
                continue
            labels = [l["name"] for l in item.get("labels", [])]
            if filter_item(item):
                vagas_filtradas.append({
                    "id": f"gh_{item['id']}",
                    "fonte": repo,
                    "titulo": item["title"],
                    "descricao": item.get("body") or "",
                    "url": item["html_url"],
                })
                #print(f"[{repo} {item['title']} | Labels: {labels} | {item['html_url']}]")
    return vagas_filtradas

if __name__ == "__main__":
    vagas = access_reddit()
    print(f"[+] Total após filtro: {len(vagas)}")