import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
RES_DIR = BASE_DIR / "res"
PERFIL_DIR = RES_DIR / "perfil_linkedin"
SCREENSHOT_FILE = RES_DIR / "debug_extractor.png"

def extrair_descricao_vaga(page, url):
    try:
        print(f"[*] Acessando vaga: {url}")
        page.goto(url)
        page.wait_for_load_state("domcontentloaded")
        
        # Espera absoluta para garantir que o React montou a página inteira
        page.wait_for_timeout(3500)
        
        print("[*] Localizando container principal e expandindo descrição...")
        
        # Usa os identificadores de ouro descobertos no print do DevTools
        texto_vaga = page.evaluate("""
            () => {
                // 1. Isola o container principal usando os IDs expostos pelo LinkedIn
                const container = document.querySelector('div[data-sdui-screen*="JobDetails"]') || 
                                  document.querySelector('#workspace') || 
                                  document.querySelector('main') || 
                                  document.body;

                // 2. Procura e clica no botão "Ver mais" apenas dentro do container
                const botoes = Array.from(container.querySelectorAll('button'));
                const btnVerMais = botoes.find(b => {
                    const txt = (b.innerText || '').toLowerCase();
                    return (txt.includes('ver mais') || txt.includes('show more') || txt.includes('exibir mais')) && b.offsetHeight > 0;
                });
                
                if (btnVerMais) {
                    btnVerMais.click();
                }

                return new Promise(resolve => {
                    // Espera 1 segundo para o texto expandir após o clique
                    setTimeout(() => {
                        // 3. Busca a âncora visual de humanos "Sobre a vaga"
                        const headers = Array.from(container.querySelectorAll('h2, div, section, h3'));
                        const headerSobre = headers.find(h => {
                            const txt = (h.innerText || '').toLowerCase().trim();
                            return txt === 'sobre a vaga' || txt === 'about the job' || txt === 'descrição da vaga';
                        });

                        // Se achar "Sobre a vaga", sobe nas tags pai para pegar o bloco de texto inteiro
                        if (headerSobre && headerSobre.parentElement) {
                            let blocoTexto = headerSobre.parentElement;
                            if (blocoTexto.innerText.length < 200 && blocoTexto.parentElement) {
                                blocoTexto = blocoTexto.parentElement;
                            }
                            resolve(blocoTexto.innerText.trim());
                        } 
                        else {
                            // FALLBACK: Se não achar o título, raspa todo o texto limpo do Workspace
                            resolve(container.innerText.trim());
                        }
                    }, 1000);
                });
            }
        """)
        
        return texto_vaga
        
    except Exception as e:
        page.screenshot(path=str(SCREENSHOT_FILE))
        print(f"[-] Erro ao extrair descrição de {url}: {e}")
        return ""

if __name__ == "__main__":
    # Teste na primeira vaga da IT BSM
    url_teste = "https://www.linkedin.com/jobs/view/4404026219/"
    
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PERFIL_DIR),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
            viewport={"width": 1366, "height": 768},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.pages[0] if context.pages else context.new_page()
        
        texto = extrair_descricao_vaga(page, url_teste)
        
        print("\n[+] Descrição capturada com sucesso:")
        print("=" * 60)
        
        if len(texto) > 1000:
            print(texto[:1000] + "\n\n[... TEXTO TRUNCADO PARA O TERMINAL ...]")
        else:
            print(texto)
            
        print("=" * 60)
        print(f"[+] Total de caracteres extraídos: {len(texto)}")
        
        context.close()