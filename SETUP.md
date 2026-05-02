# Setup Guide — Telegram Market Research Bot

## Step 1: Create Your Telegram Bot

1. Open Telegram and search for **@BotFather**
2. Send the command `/newbot`
3. BotFather will ask for a **name** (e.g. `My Market Brief`) — this is the display name
4. Then a **username** (e.g. `mymarketbrief_bot`) — must end in `bot`, must be unique
5. BotFather replies with your **bot token** — looks like `123456789:ABCdefGhIJKlmNoPQRsTUVwxYZ`
6. Save that token — you'll need it shortly

## Step 2: Get Your Telegram Chat ID

You need to tell the bot where to send messages. The easiest way:

1. Start a chat with your new bot (search for it in Telegram and press **Start**)
2. Send it any message (e.g. `hello`)
3. Open this URL in your browser, replacing `YOUR_TOKEN` with your actual token:
   ```
   https://api.telegram.org/botYOUR_TOKEN/getUpdates
   ```
4. Look for `"chat":{"id":XXXXXXXXX}` in the JSON response
5. That number is your **Chat ID**

> **Tip:** If you want the bot to post to a group or channel instead, add the bot to that group, send a message there, then check `getUpdates` — the chat ID will be the group's ID (usually a negative number).

## Step 3: Get Your Anthropic API Key

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Navigate to **API Keys** and create a new key
3. Save it — you'll only see it once

## Step 4: Add GitHub Secrets

This is how the GitHub Actions workflow gets your credentials without them being in the code.

1. Go to your GitHub repository
2. Click **Settings → Secrets and variables → Actions**
3. Click **New repository secret** and add these three secrets:

| Name | Value |
|------|-------|
| `TELEGRAM_BOT_TOKEN` | Your bot token from Step 1 |
| `TELEGRAM_CHAT_ID` | Your chat ID from Step 2 |
| `ANTHROPIC_API_KEY` | Your API key from Step 3 |

## Step 5: Enable GitHub Actions

1. Go to your repository → **Actions** tab
2. If prompted, click **"I understand my workflows, go ahead and enable them"**
3. The workflow will now run automatically at **9:00 AM SGT (Monday–Friday)**

## Step 6: Test It Manually

You can trigger a test run at any time:

1. Go to **Actions → Daily Market Update**
2. Click **"Run workflow"** → **"Run workflow"** (green button)
3. Watch the logs — the full run takes about 3–5 minutes
4. Check your Telegram for the message

## Running Locally (Optional)

To test on your own machine:

```bash
# Clone the repo and install dependencies
pip install -r requirements.txt

# Copy the example env file and fill in your credentials
cp .env.example .env
# Edit .env with your actual tokens

# Run the bot
cd src
python main.py
```

## What the Bot Sends

Every weekday at 9 AM SGT you'll receive a Telegram message with:

- **Market Sentiment** — CNN Fear & Greed index + VIX interpretation
- **Singapore Recap** — STI post-market summary (yesterday's close)
- **US Pre-Market Preview** — S&P 500 / Nasdaq futures + session outlook
- **Top 3 SG Stock Picks** — each with full fundamental analysis (P/E, growth, debt, ROE),
  technical analysis (RSI, MACD, moving averages, Bollinger Bands), confluence reasoning,
  price target with projected % upside, and key risk
- **Top 3 US Stock Picks** — same format

## Cost Estimate

| Service | Cost |
|---------|------|
| GitHub Actions | Free (uses ~5 min/day of the 2,000 free min/month) |
| Yahoo Finance (yfinance) | Free |
| Claude API (claude-sonnet-4-6) | ~$0.03–0.05 per daily message |
| Telegram Bot API | Free |

**Total: ~$1/month**

## Troubleshooting

**Bot doesn't send a message:**
- Check the GitHub Actions logs for errors
- Verify all three secrets are set correctly (no extra spaces)
- Make sure you sent the bot a `/start` message before the first run

**"Chat not found" error:**
- Double-check your Chat ID (must include the `-` for group chats)
- Make sure you've started a conversation with the bot

**yfinance data errors:**
- Yahoo Finance occasionally has outages or rate limits — the next day's run will succeed
- Check the Actions logs; partial data will still produce a briefing
