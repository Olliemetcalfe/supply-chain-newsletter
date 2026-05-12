#!/usr/bin/env python3
import os
import requests
from datetime import datetime, timedelta
from collections import defaultdict

import sendgrid
from sendgrid.helpers.mail import Mail

NEWSAPI_KEY = os.environ["NEWSAPI_KEY"]
SENDGRID_API_KEY = os.environ["SENDGRID_API_KEY"]
FROM_EMAIL = os.environ["FROM_EMAIL"]
TO_EMAIL = os.environ["TO_EMAIL"]

SEARCH_QUERIES = [
    "supply chain UK",
    "supply chain Ireland",
    "UK logistics",
    "Ireland freight",
    "UK shipping disruption",
]

CATEGORIES = {
    "Regulatory & Compliance": {
        "color": "#e94560",
        "keywords": [
            "regulation", "customs", "tariff", "brexit", "hmrc", "compliance",
            "legislation", "policy", "duty", "border control", "sanctions", "import", "export ban",
        ],
    },
    "Economic Indicators": {
        "color": "#f4a261",
        "keywords": [
            "inflation", "freight rate", "fuel price", "investment", "recession",
            "interest rate", "sterling", "cost of goods", "gdp", "economic", "price rise",
        ],
    },
    "Technology & Innovation": {
        "color": "#2a9d8f",
        "keywords": [
            "artificial intelligence", " ai ", "automation", "digital", "blockchain",
            "erp", "wms", "iot", "robot", "software", "innovation", "electric vehicle", " ev ",
            "autonomous", "drone",
        ],
    },
    "Workforce & Sustainability": {
        "color": "#457b9d",
        "keywords": [
            "driver shortage", "skills shortage", "workforce", "strike", "labour",
            "esg", "sustainability", "carbon", "emissions", "net zero", "hiring",
            "recruitment", "haulier",
        ],
    },
    "Infrastructure & Geography": {
        "color": "#7b2d8b",
        "keywords": [
            "port", "dublin", "belfast", "felixstowe", "dover", "shipping lane",
            "rail freight", "motorway", "warehouse", "channel tunnel", "irish sea",
            "congestion", "road", "infrastructure",
        ],
    },
}


def fetch_articles():
    from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    articles = []
    seen_urls = set()

    for query in SEARCH_QUERIES:
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": query,
                "from": from_date,
                "language": "en",
                "sortBy": "relevancy",
                "pageSize": 20,
                "apiKey": NEWSAPI_KEY,
            },
            timeout=10,
        )
        resp.raise_for_status()
        for article in resp.json().get("articles", []):
            url = article.get("url", "")
            title = article.get("title", "")
            if url not in seen_urls and title and "[Removed]" not in title:
                seen_urls.add(url)
                articles.append(article)

    return articles


def categorize(articles):
    buckets = defaultdict(list)

    for article in articles:
        text = f"{article.get('title', '')} {article.get('description', '')}".lower()
        for cat_name, cat_info in CATEGORIES.items():
            if any(kw in text for kw in cat_info["keywords"]):
                buckets[cat_name].append(article)
                break

    return {cat: arts[:5] for cat, arts in buckets.items()}


def build_html(categorized):
    week_str = datetime.now().strftime("%d %B %Y")

    sections_html = ""
    for cat_name, articles in categorized.items():
        if not articles:
            continue
        color = CATEGORIES[cat_name]["color"]

        articles_html = ""
        for a in articles:
            title = a.get("title", "Untitled").split(" - ")[0].split(" | ")[0]
            description = a.get("description") or ""
            if len(description) > 220:
                description = description[:220] + "…"
            source = a.get("source", {}).get("name", "")
            pub_date = (a.get("publishedAt") or "")[:10]
            url = a.get("url", "#")

            articles_html += f"""
            <div style="border-left:3px solid {color};padding:10px 14px;margin:10px 0;background:#f8f9fa;border-radius:0 6px 6px 0;">
              <a href="{url}" style="color:#1a1a2e;text-decoration:none;font-weight:600;font-size:14px;line-height:1.4;">{title}</a>
              <p style="color:#555;font-size:13px;margin:5px 0 0;line-height:1.5;">{description}</p>
              <p style="color:#999;font-size:12px;margin:4px 0 0;">{source} &bull; {pub_date}</p>
            </div>"""

        sections_html += f"""
        <div style="margin-bottom:32px;">
          <h2 style="color:{color};font-size:17px;font-weight:700;border-bottom:2px solid {color};padding-bottom:7px;margin-bottom:14px;">{cat_name}</h2>
          {articles_html}
        </div>"""

    if not sections_html:
        sections_html = '<p style="color:#777;">No articles found this week.</p>'

    total = sum(len(v) for v in categorized.values())

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"></head>
<body style="margin:0;padding:0;background:#eef0f3;font-family:'Segoe UI',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#eef0f3;padding:28px 0;">
    <tr><td align="center">
      <table width="640" cellpadding="0" cellspacing="0" style="background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,0.08);">

        <tr><td style="background:linear-gradient(135deg,#1a1a2e 0%,#0f3460 100%);padding:36px 44px;text-align:center;">
          <p style="color:#a8dadc;font-size:12px;letter-spacing:2px;margin:0 0 6px;text-transform:uppercase;">Weekly Intelligence Digest</p>
          <h1 style="color:#fff;margin:0;font-size:24px;letter-spacing:0.5px;">UK &amp; Ireland Supply Chain</h1>
          <p style="color:#a8dadc;margin:10px 0 0;font-size:14px;">{week_str} &bull; {total} articles across {len(categorized)} categories</p>
        </td></tr>

        <tr><td style="padding:36px 44px;">
          <p style="color:#666;font-size:14px;line-height:1.6;margin:0 0 28px;border-bottom:1px solid #eee;padding-bottom:20px;">
            Your weekly roundup of supply chain developments across the UK and Ireland, covering
            regulatory changes, economic signals, technology shifts, workforce trends, and infrastructure news.
          </p>
          {sections_html}
        </td></tr>

        <tr><td style="background:#1a1a2e;padding:18px 44px;text-align:center;">
          <p style="color:#666;font-size:11px;margin:0;">
            Automated digest &bull; Powered by NewsAPI &bull; Delivered every Monday at 7am UTC
          </p>
        </td></tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""


def send_email(html_body):
    subject = f"UK & Ireland Supply Chain Digest — {datetime.now().strftime('%d %b %Y')}"
    message = Mail(
        from_email=FROM_EMAIL,
        to_emails=TO_EMAIL,
        subject=subject,
        html_content=html_body,
    )
    sg = sendgrid.SendGridAPIClient(api_key=SENDGRID_API_KEY)
    response = sg.send(message)
    print(f"Sent — status {response.status_code}")


if __name__ == "__main__":
    print("Fetching articles…")
    articles = fetch_articles()
    print(f"  {len(articles)} unique articles found")

    print("Categorizing…")
    categorized = categorize(articles)
    for cat, arts in categorized.items():
        print(f"  {cat}: {len(arts)}")

    print("Building email…")
    html = build_html(categorized)

    print("Sending…")
    send_email(html)
    print("Done.")
