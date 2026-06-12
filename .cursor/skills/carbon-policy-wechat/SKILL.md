---
name: carbon-policy-wechat
description: Draft Chinese WeChat public-account policy interpretation articles from recent carbon-related official news. Use when the user asks for“双碳”“温室气体”“碳达峰”“碳中和”“碳足迹”“气候变化”“零碳”等涉碳新闻监测、政策解读、微信公众号文章、DOCX 导出、来源标注或每日低碳政策内容生产。
---

# Carbon Policy WeChat

## Core Rule

Do not fabricate news, document numbers, data, dates, titles, or source URLs. If source evidence cannot be verified, exclude it and write the reason to the run log.

## Target Sources

Check these official sites first:

- [https://mee.gov.cn/](https://mee.gov.cn/)
- [https://www.ndrc.gov.cn/](https://www.ndrc.gov.cn/)
- [https://www.miit.gov.cn/](https://www.miit.gov.cn/)
- [https://www.mnr.gov.cn/](https://www.mnr.gov.cn/)
- [https://www.mot.gov.cn/](https://www.mot.gov.cn/)
- [https://www.gov.cn/](https://www.gov.cn/)
- [https://www.ipcc.ch/](https://www.ipcc.ch/)
- [https://unfccc.int/](https://unfccc.int/)
- [https://commission.europa.eu/index_en](https://commission.europa.eu/index_en)

Treat duplicate URLs, mirrored pages, and repeated `gov.cn` entries as one source.

## Trigger Keywords

Use Chinese and English variants when searching titles:

- 双碳
- 温室气体
- 碳达峰
- 碳中和
- 碳足迹
- 气候变化
- 零碳
- greenhouse gas
- carbon peak
- carbon neutrality
- carbon footprint
- climate change
- net zero

Only include items published or clearly updated within the most recent 48 hours. If the page has no reliable date, do not use it unless the user explicitly confirms it.

## Workflow

1. Create a timestamped folder such as `outputs/carbon-policy-wechat/YYYYMMDD-HHMMSS/`.
2. Collect candidate news from the target sources. Save URLs, titles, dates, source names, and extracted evidence snippets to `candidates.json`.
3. Verify every candidate by opening the original page and checking:
  - title contains at least one trigger keyword;
  - publication/update time is within 48 hours;
  - page content supports the policy interpretation;
  - data and document numbers are present in the source before use.
4. Compare against previous articles in `outputs/carbon-policy-wechat/`. Avoid reusing the same news angle, examples, quoted paragraphs, or policy framing from the immediately previous article.
5. Draft one or more WeChat articles, each around 1500 Chinese characters. Each article must have:
  - an attention-grabbing title;
  - a short hook;
  - clear policy background;
  - analysis of policy signals, implementation effects, and industry implications;
  - practical conclusion;
  - original source list at the end.
6. Export each article to `.docx` with clean WeChat-ready formatting.
7. On any failure, write a concise entry to `run.log` and continue with the next source when safe.

## Writing Requirements

- Write in polished Simplified Chinese for a WeChat public account.
- Use Chinese double quotation marks `“` and `”` (U+201C / U+201D) for emphasis, slogans, and quoted phrases. Do not use corner brackets `「」` or ASCII straight `"` quotes.
- Keep the structure clean: title, lead paragraph, section headings, body, conclusion, and source list.
- Do not overuse bullet lists; use them only where they improve readability.
- Use fresh framing compared with the last generated article.
- Never cite unsourced statistics or invented policy document numbers.
- If no qualified news exists in the last 48 hours, report that no article was generated and keep the log.

## Output Layout

Recommended files in each timestamped folder:

```text
outputs/carbon-policy-wechat/YYYYMMDD-HHMMSS/
├── candidates.json
├── article-01.md
├── article-01.docx
└── run.log
```

For multiple articles, use `article-02.md`, `article-02.docx`, etc.

## Utility Script

Use `scripts/carbon_wechat_tools.py` for deterministic helper tasks:

```bash
python .cursor/skills/carbon-policy-wechat/scripts/carbon_wechat_tools.py init
python .cursor/skills/carbon-policy-wechat/scripts/carbon_wechat_tools.py export-docx outputs/carbon-policy-wechat/YYYYMMDD-HHMMSS/article-01.md
python .cursor/skills/carbon-policy-wechat/scripts/carbon_wechat_tools.py check-article outputs/carbon-policy-wechat/YYYYMMDD-HHMMSS/article-01.md
```

The script does not invent or generate article facts. It creates folders, logs failures, checks basic source-section requirements, and exports Markdown drafts to DOCX.

## Dependencies

Install only when needed:

```bash
python -m pip install python-docx
```

