import os
import html
import telebot
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise ValueError("Token Telegram não encontrado")      
CHAT_ID = os.getenv("BOT_CHAT_ID")
if not CHAT_ID:
    raise ValueError("CHAT_ID não encontrado, tente enviar um 'oi' para o bot")

bot = telebot.TeleBot(TOKEN)
updates = bot.get_updates()

def enviar_notificacao(message: str, path: str = ""):
    try:
        print("[*] Enviando alerta para o Telegram...")
        bot.send_message(chat_id=CHAT_ID, text=message, parse_mode="HTML", disable_web_page_preview=True)

        if path:
            with open(path, "rb") as arquivo:
                bot.send_document(chat_id=CHAT_ID, document=arquivo)

        print("[+] Mensagem e currículo enviados com sucesso!")
    except Exception as e:
        print(f"[-] Erro ao enviar alerta para o Telegram: {e}")