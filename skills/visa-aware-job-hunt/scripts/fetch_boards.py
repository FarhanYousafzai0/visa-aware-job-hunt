#!/usr/bin/env python3
"""Read open jobs from companies' public job feeds (Greenhouse, Lever, Ashby). Standard library only, no login or key.

python3 fetch_boards.py --boards greenhouse:examplecompany lever:other ashby:third [--title "engineer|developer"] --out found.json
The name after the colon is the one in the company's careers link, such as jobs.lever.co/NAME.
Contacts only: boards-api.greenhouse.io, api.lever.co, api.ashbyhq.com
"""
import argparse
import datetime as dt
import html
import json
import re
import time
import urllib.error
import urllib.request

URLS = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
        "lever": "https://api.lever.co/v0/postings/{}?mode=json",
        "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true"}


def text(s):
    s = html.unescape(html.unescape(s or ""))
    s = re.sub(r"<(?:br|/p|/li|/h\d|/div)[^>]*>", "\n", s, flags=re.I)
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\xa0]+", " ", re.sub(r"<[^>]+>", " ", s))).strip()


def parse(kind, name, data):
    for j in data if kind == "lever" else data.get("jobs", []):
        if kind == "greenhouse":
            yield {"company": j.get("company_name") or name, "title": j.get("title"), "location": (j.get("location") or {}).get("name"),
                   "url": j.get("absolute_url"), "posted": (j.get("first_published") or "")[:10], "description": text(j.get("content"))}
        elif kind == "lever":
            parts = [j.get("descriptionPlain") or text(j.get("description"))]
            parts += [f"{s.get('text', '')}\n{text(s.get('content'))}" for s in j.get("lists") or []]
            parts.append(j.get("additionalPlain") or "")
            made = j.get("createdAt")
            yield {"company": name, "title": j.get("text"), "location": (j.get("categories") or {}).get("location"), "url": j.get("hostedUrl"),
                   "posted": dt.datetime.fromtimestamp(made / 1000, dt.timezone.utc).date().isoformat() if made else "",
                   "description": "\n".join(p for p in parts if p)}
        elif j.get("isListed", True):
            yield {"company": name, "title": j.get("title"), "location": j.get("location"), "url": j.get("jobUrl"),
                   "posted": (j.get("publishedAt") or "")[:10], "description": j.get("descriptionPlain") or text(j.get("descriptionHtml"))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boards", nargs="+", required=True)
    ap.add_argument("--title", default="", help="keep titles that match this pattern")
    ap.add_argument("--out", default="found.json")
    a = ap.parse_args()
    found = []
    for item in a.boards[:40]:
        kind, _, name = item.partition(":")
        if kind not in URLS or not re.fullmatch(r"[\w.-]+", name):
            print(f"Skipped {item}: use greenhouse:NAME, lever:NAME or ashby:NAME")
            continue
        try:
            req = urllib.request.Request(URLS[kind].format(name), headers={"User-Agent": "job-hunt-skill/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                jobs = [{**j, "source": kind} for j in parse(kind, name, json.load(r))]
        except (urllib.error.URLError, ValueError, TimeoutError) as e:
            print(f"{item}: could not read it ({e})")
            continue
        keep = [j for j in jobs if re.search(a.title, j["title"] or "", re.I)]
        found += keep
        print(f"{item}: {len(keep)} of {len(jobs)} jobs kept")
        time.sleep(1)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(found, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(found)} jobs to {a.out}. Add country, must_have and years_required after reading each one.")


if __name__ == "__main__":
    main()
