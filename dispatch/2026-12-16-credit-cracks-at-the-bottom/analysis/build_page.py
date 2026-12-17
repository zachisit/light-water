"""Builds ../index.html from page/body.html, page/footer.html and out/snapshot.json (history table, JSON-LD, word count)."""
import html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__)); POST = os.path.dirname(HERE)
SLUG = os.path.basename(POST)
URL = f"https://lightwaterdispatch.com/dispatch/{SLUG}/"
TITLE = "Credit Is Cracking at the Bottom"
DESC = "Since late August, CCC spreads are up 344bp and the weakest-balance-sheet stocks are down 27%. Investment grade has barely moved. A market read."
OG_DESC = ("CCC-rated spreads up 344bp since 28 August, high yield up 131bp, investment grade up 24bp. Weak-balance-sheet stocks down 26.6% "
           "against 10.3% for the S&P 500. What happened, what didn't, and what to watch.")
TW_DESC = "CCC spreads +344bp since 28 Aug; investment grade +24bp. Weak-balance-sheet stocks -26.6% vs -10.3% for the S&P 500."
J = json.load(open(f"{HERE}/out/snapshot.json"))

f = lambda x: ("+" if x > 0 else "&minus;" if x < 0 else "") + f"{abs(x):.1f}%"
names = {"2011 debt ceiling, euro crisis": "2011 debt ceiling, euro crisis", "2015-16 energy credit stress": "2015-16 energy bust",
         "Q4 2018": "Q4 2018", "2020 Covid crash": "2020 Covid crash", "2022 rate shock": "2022 rate shock",
         "2026, since the high-yield low": "2026, since 28 August"}
rows = []
for e in J["history"]:
    sep = ' class="lw-sep"' if e["episode"].startswith("2026") else ""
    bp = e["baa10y_change_bp"]
    rows.append(f'          <tr{sep}><td>{names[e["episode"]]}</td><td>{f(e["weakest_pct"])}</td><td>{f(e["strongest_pct"])}</td>'
                f'<td>{f(e["spy_pct"])}</td><td>{"+" if bp > 0 else "&minus;" if bp < 0 else ""}{abs(bp)}bp</td></tr>')
body = open(f"{HERE}/page/body.html").read().replace("@@HIST@@", "\n".join(rows))
footer = open(f"{HERE}/page/footer.html").read()

txt = lambda t: html.unescape(re.sub("<[^>]+>", "", t)).strip()
faq = body[body.index('id="faq-heading"'):]
qa = re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", faq, re.S)
words = len(txt(re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", "<h1>" + TITLE + "</h1>" + body, flags=re.S)).split())
mins = max(1, round(words / 230))
img = lambda n: URL + n
article_ld = {"@context": "https://schema.org", "@type": "Article", "headline": TITLE, "description": OG_DESC,
              "image": [img("og-preview.png"), img("fig-spreads.png"), img("fig-stocks.png"), img("fig-history.png")],
              "datePublished": "2026-12-16", "dateModified": "2026-12-16",
              "author": {"@type": "Organization", "name": "Light Water Capital", "url": "https://lightwaterdispatch.com"},
              "publisher": {"@type": "Organization", "name": "Light Water Capital",
                            "logo": {"@type": "ImageObject", "url": "https://lightwaterdispatch.com/assets/light-water-transparent-cropped-logo.PNG"}},
              "mainEntityOfPage": {"@type": "WebPage", "@id": URL}, "articleSection": "Research", "wordCount": words,
              "keywords": ["credit spreads", "CCC spreads", "high yield", "investment grade", "Baa spread", "balance sheets", "interest coverage"]}
faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": txt(q), "acceptedAnswer": {"@type": "Answer", "text": txt(a)}} for q, a in qa]}
crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
    {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://lightwaterdispatch.com/"},
    {"@type": "ListItem", "position": 2, "name": "The Dispatch", "item": "https://lightwaterdispatch.com/dispatch/"},
    {"@type": "ListItem", "position": 3, "name": TITLE, "item": URL}]}
ld = lambda o: '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False, separators=(",", ":")) + "</script>"
e = html.escape
share = ("https://twitter.com/intent/tweet?text=" + "Credit%20is%20cracking%20at%20the%20bottom%3A%20CCC%20spreads%20%2B344bp%20since%20late%20August%2C%20"
         "investment%20grade%20%2B24bp.&url=" + URL)

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-ZTK7L0CNSR"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','G-ZTK7L0CNSR');</script>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="darkreader-lock">
  <title>{e(TITLE)} | Light Water Capital</title>
  <meta name="description" content="{e(DESC)}">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{URL}">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{URL}">
  <meta property="og:title" content="{e(TITLE)} | Light Water Capital">
  <meta property="og:description" content="{e(OG_DESC)}">
  <meta property="og:site_name" content="Light Water Capital">
  <meta property="og:locale" content="en_US">
  <meta property="og:image" content="{img('og-preview.png')}">
  <meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="Change in US corporate bond spreads in 2026: CCC and lower up 485 basis points, all high yield up 110, investment grade up 24">
  <meta property="article:published_time" content="2026-12-16">
  <meta property="article:modified_time" content="2026-12-16">
  <meta property="article:author" content="Light Water Capital"><meta property="article:section" content="Research">
  <meta property="article:tag" content="Credit Spreads"><meta property="article:tag" content="High Yield"><meta property="article:tag" content="Balance Sheets"><meta property="article:tag" content="U.S. Equities">
  <meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(TITLE)}">
  <meta name="twitter:image" content="{img('og-preview.png')}">
  <meta name="twitter:image:alt" content="Change in US corporate bond spreads in 2026 by rating">
  <meta name="twitter:description" content="{e(TW_DESC)}">
  <meta name="keywords" content="credit spreads, CCC spreads, high yield, junk bonds, investment grade, Baa spread, balance sheets, interest coverage, Light Water Capital">
  {ld(article_ld)}
  {ld(faq_ld)}
  {ld(crumb_ld)}
  <link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,600;1,300;1,400&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
  <link rel="icon" type="image/svg+xml" href="../../assets/favicon.svg"><link rel="manifest" href="/site.webmanifest"><meta name="theme-color" content="#1E3A5F">
  <link rel="stylesheet" href="../../assets/site.css?v=20261201c">
  <link rel="stylesheet" href="../article.css?v=20261201c">
  <style>
    .table-scroll table.lw-tb {{ min-width: 0; }}
    .lw-tb td:not(:first-child), .lw-tb th:not(:first-child) {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .lw-tb caption {{ caption-side: bottom; text-align: left; font-size: 12.5px; color: #5E5E5B; padding: 10px 14px; }}
    .lw-tb tr.lw-sep td {{ border-top: 2px solid #1E3A5F; }}
    .lw-key {{ list-style: none; padding: 0; margin: 0; }}
    .lw-key li {{ padding: 7px 0; border-bottom: 1px solid rgba(30,58,95,0.12); }}
    .lw-key li:last-child {{ border-bottom: 0; }}
    .lw-faq h3 {{ font-size: 1.05em; margin: 1.4em 0 0.4em; color: #1E3A5F; }}
    @media print {{ #nav {{ position: static !important; }} .article-share, .article-back-wrap, .site-footer {{ display: none !important; }} figure, tr {{ break-inside: avoid; }} }}
    @media (max-width: 600px) {{ .lw-tb th, .lw-tb td {{ padding: 8px 8px; }} }}
  </style>
</head>
<body>
  <a class="skip-link" href="#main">Skip to main content</a>
  <nav id="nav" role="navigation" aria-label="Main navigation">
    <div class="container nav-inner">
      <a class="nav-home" href="../../index.html"><img class="nav-logo" src="../../assets/light-water-transparent-cropped-logo.PNG" alt="Light Water Capital"></a>
      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="nav-links" aria-label="Menu"><span class="bar" aria-hidden="true"></span></button>
      <ul class="nav-links" id="nav-links">
        <li><a href="../../index.html#about">About</a></li>
        <li><a href="../../dispatch/index.html" class="active" aria-current="page">Dispatch</a></li>
        <li><a href="../../careers/index.html">Careers</a></li>
      </ul>
    </div>
  </nav>
  <main id="main">
    <header class="article-header"><div class="article-header-inner">
      <nav class="article-breadcrumb" aria-label="Breadcrumb"><a href="../index.html">The Dispatch</a><span aria-hidden="true">&rarr;</span><span class="crumb-current">Research</span></nav>
      <div class="article-meta"><span class="article-tag">Research</span><span class="article-meta-dot" aria-hidden="true"></span><time class="article-meta-date" datetime="2026-12-16">December 2026</time><span class="article-meta-dot" aria-hidden="true"></span><span class="article-meta-read">{mins} min read</span></div>
      <h1 class="article-title">{e(TITLE)}</h1>
{body}
    </article></div>
    <div class="article-body-wrap"><div class="article-share"><span class="article-share-label">Share this article</span><a href="{share}" target="_blank" rel="noopener noreferrer" class="article-share-button">Share on X</a></div></div>
    <div class="comment-cta-wrap"><div class="comment-cta"><div class="comment-cta-eyebrow">Also in the Dispatch</div><h2 class="comment-cta-title">When junk bonds barely moved</h2><p class="comment-cta-text">On 5 November chip stocks fell 12% in a day while high-yield bonds slipped just 0.3%. We traced that selloff from 4 a.m. to the close.</p><a href="../2026-11-05-ai-chip-selloff/" class="comment-cta-button">Read the chip selloff note</a></div></div>
    <div class="article-back-wrap"><a href="../index.html" class="article-back" aria-label="Back to The Dispatch">&larr; Back to the Dispatch</a></div>
  </main>
{footer}"""
open(f"{POST}/index.html", "w").write(page)
print("words", words, "min", mins, "desc", len(DESC), "og", len(OG_DESC), "tw", len(TW_DESC))
