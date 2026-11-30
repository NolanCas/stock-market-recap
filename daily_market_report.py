"""Daily stock market report.

Setup:   pip install yfinance pandas feedparser
Run:     python daily_market_report.py
Output:  report_YYYY-MM-DD.md (and an email if EMAIL_* variables are set)

Email: sends to DEFAULT_EMAIL below (assumes a Gmail address). The only thing
you must supply is a Gmail App Password in the EMAIL_APP_PASSWORD variable.
Optional overrides: EMAIL_TO, EMAIL_FROM.
"""
import datetime as dt
import os
import smtplib
from email.message import EmailMessage

import feedparser
import pandas as pd
import yfinance as yf

DEFAULT_EMAIL = "nolancas22@gmail.com"  # change if your address is different

INDEXES = {"S&P 500": "^GSPC", "Nasdaq": "^IXIC", "Dow": "^DJI",
           "VIX (fear gauge)": "^VIX", "10-yr yield": "^TNX"}
WATCHLIST = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "JPM", "KO", "COST"]  # edit me
MARKET_FEED = "https://finance.yahoo.com/news/rssindex"
TICKER_FEED = "https://feeds.finance.yahoo.com/rss/2.0/headline?s={}&region=US&lang=en-US"


def daily_change(tickers):
    """Last close and % change vs the previous close."""
    px = yf.download(list(tickers), period="10d", auto_adjust=True, progress=False)["Close"]
    px = px.ffill()
    last, prev = px.iloc[-1], px.iloc[-2]
    return pd.DataFrame({"last": last, "pct": (last / prev - 1) * 100})


def headlines(url, n):
    try:
        return feedparser.parse(url).entries[:n]
    except Exception:
        return []


def build_report():
    today = dt.date.today().isoformat()
    out = [f"# Market Report: {today}", ""]

    # 1. Indexes
    out += ["## Market snapshot", "", "| Index | Level | Change |", "|---|---|---|"]
    idx = daily_change(INDEXES.values())
    for name, t in INDEXES.items():
        if t in idx.index and pd.notna(idx.loc[t, "pct"]):
            out.append(f"| {name} | {idx.loc[t, 'last']:,.2f} | {idx.loc[t, 'pct']:+.2f}% |")

    # 2. Watchlist movers
    w = daily_change(WATCHLIST).dropna().sort_values("pct")
    out += ["", "## Watchlist movers", "", "**Biggest gainers**"]
    out += [f"- {t}: {r.pct:+.2f}% (${r['last']:,.2f})" for t, r in w.tail(3)[::-1].iterrows()]
    out += ["", "**Biggest decliners**"]
    out += [f"- {t}: {r.pct:+.2f}% (${r['last']:,.2f})" for t, r in w.head(3).iterrows()]

    # 3. Headlines
    out += ["", "## Top market headlines", ""]
    out += [f"- [{e.title}]({e.link})" for e in headlines(MARKET_FEED, 8)]

    movers = list(w.head(2).index) + list(w.tail(2).index)
    out += ["", "## Why the movers moved (headlines)"]
    for t in movers:
        out += ["", f"**{t}**"]
        out += [f"- [{e.title}]({e.link})" for e in headlines(TICKER_FEED.format(t), 3)]

    out += ["", "_General information only, not financial advice. Data may be delayed._"]
    return today, "\n".join(out)


def send_email(subject, body):
    to = os.getenv("EMAIL_TO") or DEFAULT_EMAIL
    sender = os.getenv("EMAIL_FROM") or DEFAULT_EMAIL
    pw = os.getenv("EMAIL_APP_PASSWORD")
    if not pw:
        print("No EMAIL_APP_PASSWORD set, so the email was not sent.")
        return
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, sender, to
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(sender, pw)
        s.send_message(msg)


if __name__ == "__main__":
    today, report = build_report()
    with open(f"report_{today}.md", "w", encoding="utf-8") as f:
        f.write(report)
    print(report)
    send_email(f"Market Report {today}", report)
