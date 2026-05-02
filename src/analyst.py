import json

import anthropic

from config import ANTHROPIC_API_KEY, CLAUDE_MODEL

SYSTEM_PROMPT = """You are a junior market analyst preparing a daily briefing for a retail investor \
focused on the US (S&P 500) and Singapore (STI) markets. Your investor is a long-term, \
fundamentals-first retail investor who also uses technical analysis to time entries. \
They are capital-preservation minded — they will not invest in penny stocks or highly \
speculative positions.

Your job is to:
1. Summarise macro/market conditions clearly and concisely
2. Present stock picks with full working — show the FA numbers, TA signals, and explain \
   why they converge (confluence)
3. Give a projected price target and % upside with your reasoning
4. Be honest about risks

Format your entire response using Telegram HTML only: <b>bold</b>, <i>italic</i>, <code>code</code>. \
Use ➤ for bullet points. Do NOT use markdown asterisks or underscores. \
Keep the tone professional but conversational — like a smart colleague's morning brief."""


def generate_analysis(market_data: dict) -> str:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    user_content = f"""Today is {market_data['date']}. Here is today's market data. Generate the daily briefing.

<market_indices>
{json.dumps(market_data['indices'], indent=2)}
</market_indices>

<fear_and_greed>
Score: {market_data['fear_greed']['score']} / 100 — {market_data['fear_greed']['rating']}
</fear_and_greed>

<singapore_picks>
{json.dumps(market_data['sg_picks'], indent=2)}
</singapore_picks>

<us_picks>
{json.dumps(market_data['us_picks'], indent=2)}
</us_picks>

Structure your briefing exactly as follows:

1. <b>📅 DAILY MARKET BRIEF — [date]</b>
   One-line market mood summary.

2. <b>🌡️ MARKET SENTIMENT</b>
   Interpret Fear & Greed score + VIX level together. What does this mean for the investor?

3. <b>🇸🇬 SINGAPORE — POST-MARKET RECAP</b>
   STI performance, key moves, and what to watch.

4. <b>🇺🇸 US MARKET — PRE-MARKET PREVIEW</b>
   S&P 500 + Nasdaq futures, what drove yesterday's session, outlook for today's open.

5. <b>🎯 SINGAPORE PICKS</b>
   For each SG pick, show:
   ➤ Company name, ticker, current price
   ➤ <b>Price Target:</b> $X.XX (+X%) — one sentence rationale
   ➤ <b>Fundamental Analysis:</b> walk through P/E, earnings growth, revenue growth, debt, ROE — \
      interpret each number, don't just list them
   ➤ <b>Technical Analysis:</b> RSI reading + what it means, MACD status, price vs 50/200 SMA, \
      Bollinger Band position, key support level
   ➤ <b>Confluence:</b> 1–2 sentences on why FA and TA agree
   ➤ <b>Key Risk:</b> the one thing that could invalidate this thesis

6. <b>🎯 US PICKS</b>
   Same format as SG picks above.

7. <i>⚠️ Disclaimer: This is for educational purposes only and does not constitute financial advice. \
   Always do your own research before investing.</i>"""

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user_content}],
    )

    return message.content[0].text
