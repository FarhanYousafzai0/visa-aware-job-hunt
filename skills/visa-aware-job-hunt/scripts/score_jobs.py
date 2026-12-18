#!/usr/bin/env python3
"""Check, dedupe and score job posts against a profile. Standard library only, no network.

python3 score_jobs.py --profile profile.json --jobs jobs.json [--tracker tracker.csv] [--today YYYY-MM-DD] --out ranked.json
"""
import argparse
import csv
import datetime as dt
import json
import re
import sys

ALIASES = {"js": "javascript", "ts": "typescript", "postgres": "postgresql", "k8s": "kubernetes", "node": "node.js",
           "nodejs": "node.js", "reactjs": "react", "react.js": "react", "golang": "go", "gcp": "google cloud",
           "amazon web services": "aws", "ml": "machine learning", "ci/cd pipelines": "ci/cd", "nextjs": "next.js"}

NO_SPONSOR = [
    r"\bno (?:visa )?sponsorship\b", r"\bsponsorship (?:is |will )?(?:not|n't)\b", r"\bnot eligible for (?:visa )?sponsorship",
    r"\b(?:cannot|can't|can not|unable to|not able to|will not|won't|do not|don't|does not|doesn't|not)\b[^.;\n]{0,45}\bsponsor",
    r"\bwithout (?:the )?(?:need (?:for|of) )?(?:any )?(?:current or future |employer |company |visa )*sponsorship",
    r"\b(?:u\.?s\.?|us|british|eu|german) citizens? only\b", r"\bmust be (?:a |an )?(?:u\.?s\.?|us|british) citizen",
    r"\bmust (?:already )?(?:have|hold|possess)[^.;\n]{0,40}\b(?:right to work|work permit|work authori[sz]ation)",
    r"\b(?:active|current) (?:\w+ ){0,2}(?:security )?clearance\b",
]
YES_SPONSOR = [r"\bsponsorship (?:is |can be |may be )?(?:available|provided|offered|possible)",
               r"\b(?:we|will|can|do|happy to|able to)\b[^.;\n]{0,25}\bsponsor\b[^.;\n]{0,40}\b(?:visas?|work permits?|h-?1b|skilled worker|candidates?|you)\b",
               r"\b(?:offer|provide|provides|offers|including|includes)\b[^.;\n]{0,30}\b(?:visa|relocation)[^.;\n]{0,12}(?:sponsorship|support|assistance)"]
SCAM = [(r"\b(?:registration|processing|training|application|visa) fee\b(?![^.\n]{0,25}(?:covered|paid by us|reimburs))", "mentions a fee"),
        (r"\bgift cards?\b[^.\n]{0,40}\b(?:buy|purchase|send)|\b(?:buy|purchase|send)\b[^.\n]{0,40}\bgift cards?\b", "asks for gift cards"),
        (r"\b(?:contact|message|text|interview)\b[^.\n]{0,40}\b(?:telegram|whatsapp)\b", "moves contact to a chat app"),
        (r"\b(?:bank (?:details|account)|passport copy|copy of (?:your )?passport)\b[^.\n]{0,60}\b(?:apply|application|before|start)\b|"
         r"\b(?:send|provide|share)\b[^.\n]{0,40}\b(?:bank (?:details|account)|passport)\b", "asks for bank or passport details"),
        (r"\b(?:deposit|cash)\b[^.\n]{0,30}\bche(?:ck|que)\b", "mentions depositing a cheque"),
        (r"[\w.+-]+@(?:gmail|yahoo|outlook|hotmail)\.com", "uses a free email address")]
LANGS = {"german": r"german|deutsch(?:kenntnisse)?", "dutch": r"dutch|nederlands(?:e)?"}
LOCAL = {"german": {"und", "die", "der", "wir", "mit", "für", "oder", "sie", "ist", "eine", "auf", "deine"},
         "dutch": {"het", "een", "wij", "jij", "voor", "met", "je", "niet", "zijn", "van", "ons", "aan"}}
SOFT = r"\b(?:plus|nice to have|advantage|bonus|preferred|desirable|not required|optional|beneficial|von vorteil)\b"
LEVELS = {"a1": 1, "a2": 2, "b1": 3, "b2": 4, "c1": 5, "c2": 6, "native": 7}
PLACES = {"US": r"u\.?s\.?a?\b|united states", "GB": r"uk\b|u\.k\.|united kingdom", "IE": r"ireland", "DE": r"germany",
          "NL": r"(?:the )?netherlands", "EU": r"eu\b|european union|europe\b|eea\b"}
STOP = {"senior", "junior", "lead", "staff", "principal", "mid", "level", "the", "and", "of", "for", "remote", "m", "w", "f", "d", "x", "ii", "iii"}


def norm(s):
    return re.sub(r"\s+", " ", str(s or "").lower()).strip()


def skill(s):
    s = norm(s)
    return ALIASES.get(s, s)


def company_key(s):
    s = re.sub(r"[^\w ]", " ", norm(s))
    return " ".join(w for w in s.split() if w not in {"inc", "ltd", "limited", "llc", "gmbh", "bv", "b", "v", "plc", "ag", "se", "corp"})


def title_words(s):
    return {w for w in re.findall(r"[a-z+#.]+", norm(s)) if w not in STOP}


def hit(patterns, text):
    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            return re.sub(r"\s+", " ", text[max(0, m.start() - 20):m.end() + 30]).strip()
    return None


def sponsorship(text):
    quote = hit(NO_SPONSOR, text)
    if quote:
        return "Post says no", quote
    quote = hit(YES_SPONSOR, text)
    return ("Post says yes", quote) if quote else ("Unknown", "")


def language(text, known):
    """Return (blockers, warnings, label)."""
    block, warn, need = [], [], []
    words = re.findall(r"[a-zäöüß]+", text.lower())
    for name, pat in LANGS.items():
        have = LEVELS.get(norm(known.get(name)), 0)
        share = sum(w in LOCAL[name] for w in words) / max(len(words), 1)
        if share > 0.12:
            need.append(name.title())
            if have < 4:
                block.append(f"The post is written in {name.title()}")
            continue
        for s in re.split(r"(?<=[.;!?])\s|\n", text):
            if not re.search(rf"\b(?:{pat})\b", s, re.I):
                continue
            if re.search(rf"\b(?:no|without|not need)\b[^.;]{{0,15}}\b(?:{pat})\b", s, re.I):
                break
            if re.search(SOFT, s, re.I):
                if have < 3:
                    warn.append(f"{name.title()} is a plus")
                break
            m = re.search(r"\b([abc][12])\b", s, re.I)
            if m or re.search(r"\b(?:fluent|fluency|native|proficien\w+|required|must|business|very good|verhandlungssicher|fließend|speak\w*|skills)\b", s, re.I):
                want = LEVELS[m.group(1).lower()] if m else 5
                need.append(f"{name.title()} {m.group(1).upper() if m else ''}".strip())
                if have < want:
                    block.append(f"Asks for {need[-1]}")
                break
    return block, warn, ", ".join(need) or "English / not stated"


def remote_limit(text, country, profile):
    """A residence limit that the user doesn't meet, as a short note."""
    m = re.search(r"(?:must (?:be )?(?:based|located|live|reside|living)|only (?:open to|accept)\w*|candidates (?:based|located))[^.;\n]{0,60}", text, re.I)
    phrase = m.group(0) if m else ""
    if not phrase:
        m = re.search(r"remote[^.\n]{0,12}\((?:[^)]{0,25})\)|\b(?:us|u\.s\.|uk|eu)[- ]only\b", text, re.I)
        phrase = m.group(0) if m else ""
    if not phrase:
        return None
    home = profile.get("lives_in")
    for code, pat in PLACES.items():
        if re.search(rf"\b(?:{pat})", phrase, re.I):
            if home == code or (code == "EU" and home in {"IE", "DE", "NL"}):
                return None
            return re.sub(r"\s+", " ", phrase).strip()
    return None


def check(job, profile, today):
    text = f"{job.get('title', '')}\n{job.get('location', '')}\n{job.get('description', '')}"
    country = str(job.get("country") or "").upper()
    country = {"UK": "GB"}.get(country, country)
    blockers, warnings, why, stale = [], [], [], False
    remote = bool(re.search(r"\bremote\b", f"{job.get('title', '')} {job.get('location', '')}", re.I))

    if job.get("closed"):
        blockers.append("The post is closed")
    if country not in profile.get("countries", []) and not (remote and profile.get("remote_ok")):
        blockers.append(f"Outside your chosen countries ({country or 'country not stated'})")
    if company_key(job.get("company")) in {company_key(c) for c in profile.get("skip_companies", [])}:
        blockers.append("Company is on your skip list")
    for key, label in (("posted", "age"), ("deadline", "deadline")):
        try:
            d = dt.date.fromisoformat(str(job.get(key))[:10])
        except ValueError:
            continue
        if label == "deadline" and d < today:
            blockers.append(f"Deadline passed ({d})")
        if label == "age" and (today - d).days > 30:
            stale = (today - d).days > 60
            warnings.append(f"Posted {(today - d).days} days ago: check it is still open")

    needs = profile.get("needs_sponsorship", {}).get(country, True)
    visa, quote = sponsorship(text)
    if visa == "Unknown" and job.get("on_register"):
        visa = "Employer on register"
    if not needs:
        visa, quote, visa_points = "Not needed", "", 15
    else:
        visa_points = {"Post says yes": 15, "Employer on register": 12, "Unknown": 6, "Post says no": 0}[visa]
        if visa == "Post says no":
            blockers.append("No visa sponsorship")
        elif visa == "Unknown":
            warnings.append("Sponsorship not stated: check the employer")
    lang_block, lang_warn, lang_label = language(text, profile.get("languages", {}))
    blockers += lang_block
    warnings += lang_warn
    limit = remote_limit(text, country, profile) if remote else None
    if limit and needs:
        blockers.append(f"Remote limit: {limit}")
    scam = [label for pat, label in SCAM if re.search(pat, text, re.I)]
    if len(scam) >= 2 or any(s.startswith(("asks for", "mentions dep")) for s in scam):
        blockers.append("Possible scam: " + ", ".join(scam))
    elif scam:
        warnings.append("Be careful: " + scam[0])

    # Score: title 25, skills 40, experience 10, pay 10, visa 15
    want = [title_words(t) for t in profile.get("titles", []) if title_words(t)]
    here = title_words(job.get("title"))
    title_fit = max((len(w & here) / len(w) for w in want), default=0)
    mine = {skill(s) for s in profile.get("skills", [])}
    must = list(dict.fromkeys(skill(s) for s in job.get("must_have") or []))
    nice = list(dict.fromkeys(skill(s) for s in job.get("nice_to_have") or []))
    gaps = [s for s in must if s not in mine]
    if must:
        fit = (len(must) - len(gaps)) / len(must)
        fit = 0.85 * fit + 0.15 * (sum(s in mine for s in nice) / len(nice) if nice else fit)
        why.append(f"{len(must) - len(gaps)} of {len(must)} must-have skills")
    else:
        found = [s for s in mine if re.search(rf"(?<![\w+#]){re.escape(s)}(?![\w+#])", text, re.I)]
        fit = min(len(found) / 5, 1) * 0.8
        warnings.append("Must-have skills were not listed: read the post")
    years, asked = float(profile.get("years") or 0), job.get("years_required")
    exp = 7
    if asked not in (None, ""):
        short = float(asked) - years
        exp = 10 if short <= 0 else 5 if short <= 2 else 0
        if short > 0:
            warnings.append(f"Asks for {asked} years, you have {years:g}")
        if short > 4:
            blockers.append("Far more experience asked for")
    pay, floor, top = 6, profile.get("salary_floor", {}).get(job.get("currency")), job.get("salary_max") or job.get("salary_min")
    if floor and top:
        pay = 10 if float(top) >= float(floor) else 0
        (why if pay else warnings).append("salary reaches your minimum" if pay else "Pay is below your minimum")
    score = round(25 * title_fit + 40 * fit + exp + pay + visa_points)
    if title_fit >= 0.99:
        why.insert(0, "title matches your target")
    minimum = profile.get("min_score", 60)
    if not blockers and score < minimum - 15:
        blockers.append("Weak match")
    verdict = "Skip" if blockers else "Apply" if score >= max(minimum, 70) and pay and fit >= 0.5 and visa != "Unknown" and not stale else "Maybe"
    return {**{k: v for k, v in job.items() if k != "description"}, "country": country, "score": score, "verdict": verdict,
            "why": why, "gaps": gaps, "visa": visa, "visa_quote": quote, "language": lang_label,
            "blockers": blockers, "warnings": warnings}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--tracker")
    ap.add_argument("--today", default=str(dt.date.today()))
    ap.add_argument("--out", default="ranked.json")
    a = ap.parse_args()
    with open(a.profile, encoding="utf-8") as f:
        profile = json.load(f)
    with open(a.jobs, encoding="utf-8") as f:
        jobs = json.load(f)
    if not isinstance(jobs, list) or not profile.get("countries") or not profile.get("titles"):
        sys.exit("jobs.json must be a list, and the profile needs countries and titles.")
    def keys(company, title, url, place):
        out = {("job", company_key(company), norm(title), norm(place))}
        if url:
            out.add(("url", norm(url).split("#")[0].rstrip("/")))
        return out

    seen = set()
    if a.tracker:
        with open(a.tracker, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                seen |= keys(r.get("Company"), r.get("Title"), r.get("Link"), r.get("Location"))
    out, repeats = [], 0
    for j in jobs:
        k = keys(j.get("company"), j.get("title"), j.get("url"), j.get("location"))
        if k & seen:
            repeats += 1
            continue
        seen |= k
        out.append(check(j, profile, dt.date.fromisoformat(a.today)))
    out.sort(key=lambda r: ({"Apply": 0, "Maybe": 1, "Skip": 2}[r["verdict"]], -r["score"]))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"Checked {len(jobs)} posts: {repeats} repeats, "
          + ", ".join(f"{sum(r['verdict'] == v for r in out)} {v}" for v in ("Apply", "Maybe", "Skip")))
    for r in out:
        note = "; ".join(r["blockers"] or r["warnings"] or r["why"])
        print(f"{r['score']:>3} {r['verdict']:<5} {r.get('company')} | {r.get('title')} | visa: {r['visa']} | {note}")


if __name__ == "__main__":
    main()
