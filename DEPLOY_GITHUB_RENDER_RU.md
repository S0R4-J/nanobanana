# Deploy Bot via GitHub + Render (Beginner)

## Important

- GitHub Pages is only for static sites (HTML/CSS/JS).
- A Telegram bot needs a server that runs 24/7.
- Easiest path: push code to GitHub, then deploy on Render.

## Already Prepared in This Project

- `render.yaml` for Render auto-deploy.
- `.env.example` with required environment variables.
- `.gitignore` so secrets are not committed.

## Step 1: Prepare Secrets

Keep real keys in local `.env` only. Do not commit secrets to GitHub.

Required values:

- `BOT_TOKEN` (from BotFather)
- `GEMINI_API_KEY`
- `ADMIN_ID` (your Telegram user ID)

## Step 2: Upload Project to GitHub

Upload the folder that contains `bot.py`, `Dockerfile`, and `render.yaml`.

## Step 3: Create Render Service

1. Open Render.
2. Click `New` -> `Blueprint`.
3. Select your GitHub repository.
4. Render reads `render.yaml` and creates the service.

## Step 4: Set Environment Variables in Render

Set these values in Render service settings:

- `BOT_TOKEN`
- `GEMINI_API_KEY`
- `ADMIN_ID`
- `WEBAPP_URL` (for example, `https://nanobanano-bot.onrender.com`)

Other values are already set in `render.yaml`.
This includes `DATABASE_URL` and `GENERATED_DIR` for persistent storage on Render disk.

## Step 5: Verify

1. Open Render logs and confirm successful startup.
2. Send `/start` to the bot in Telegram.
3. If using Telegram WebApp, verify `WEBAPP_URL` matches the deployed URL.

## Common Errors

- Bot does not start: invalid `BOT_TOKEN`.
- Gemini API errors: invalid `GEMINI_API_KEY`.
- WebApp does not open: missing or incorrect `WEBAPP_URL`.
