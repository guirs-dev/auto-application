# Auto-Application

Automated job-hunting pipeline that scrapes tech job postings, evaluates role compatibility using AI, and sends real-time alerts via Telegram.

## How It Works

1. **Scraping:** Collects junior and internship job listings from LinkedIn and tech subreddits (`r/brdev`, `r/empregos`, `r/RemoteJobs`) using Playwright.
2. **AI Scoring:** Analyzes each job description against my technical profile using the Google Gemini API (`google-genai`) and assigns a compatibility score.
3. **Persistence:** Stores processed listings in SQLite to prevent duplicate alerts.
4. **Notifications:** Sends matching opportunities directly to Telegram with a summary and application link.

## Tech Stack

- **Language:** Python 3
- **Scraping:** Playwright
- **AI / LLM:** Google Gemini API (`google-genai`)
- **Database:** SQLite
- **Notifications:** `pyTelegramBotAPI`

## Setup

1. Clone the repository and create a virtual environment:
   ```bash
   git clone git@github.com:guirs-dev/auto-application.git
   cd auto-application
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   playwright install chromium

Create a .env file in the root directory with your credentials:

Snippet de código
GEMINI_API_KEY=your_api_key
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
Run the pipeline:

Bash
python src/main.py
