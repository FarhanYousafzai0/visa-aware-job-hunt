#!/usr/bin/env python3
"""Find claims in a tailored CV that are not in the original. Standard library only, no network.

python3 check_cv.py --source original_cv.txt --tailored tailored.md [--extra confirmed_facts.txt]
FAIL = a number, date, link or email that the original doesn't have (exit code 1).
REVIEW = a name or tool that the original doesn't have: confirm it or remove it.
A clean result does not prove that a sentence is true. Read it too.
"""
import argparse
import re
import sys

HEADINGS = set("summary profile skills experience education projects languages certifications employment work history "
               "technical contact awards publications interests present cv resume january february march april may june "
               "july august september october november december jan feb mar apr jun jul aug sep sept oct nov dec i".split())
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def dates(text):
    """Turn 'March 2022' and '3/2022' into '03/2022', so a change of date style is not a new fact."""
    text = re.sub(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+((?:19|20)\d\d)\b",
                  lambda m: f"{MONTHS[m.group(1).lower()]:02d}/{m.group(2)}", text, flags=re.I)
    return re.sub(r"\b(\d)/((?:19|20)\d\d)\b", r"0\1/\2", text)


def numbers(text):
    out = set()
    for m in re.finditer(r"\b\d\d/(?:19|20)\d\d\b|\d[\d,]*(?:\.\d+)?\s?(?:%|percent\b|[kKmM]\b)?", text):
        out.add(re.sub(r"percent", "%", re.sub(r"[,\s]", "", m.group(0)).lower()))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True)
    ap.add_argument("--tailored", required=True)
    ap.add_argument("--extra")
    a = ap.parse_args()
    source = dates(read(a.source) + "\n" + (read(a.extra) if a.extra else ""))
    if len(source.split()) < 30:
        sys.exit("The original CV has almost no text. Was it a scan? Extract its text first.")
    low = source.lower()
    known = set(re.findall(r"[a-z0-9][a-z0-9+#./&-]*", low))
    known |= {p for w in known for p in re.split(r"[./&-]", w)} | {w.rstrip(".,") for w in known}
    nums = numbers(source)
    link = r"https?://\S+|[\w.+-]+@[\w-]+\.[\w.]+"
    fails, reviews = [], []
    for n, raw in enumerate(read(a.tailored).splitlines(), 1):
        line = dates(raw)
        for item in re.findall(link, line):
            if item.lower().rstrip(").,") not in low:
                fails.append((n, item, "link or email not in the original"))
        body = re.sub(link, " ", line)
        for num in sorted(numbers(body) - nums):
            fails.append((n, num, "number or date not in the original"))
        body = re.sub(r"^\s*(?:#+|[-*])\s*", "", body.replace("**", ""))
        is_list = body.count(",") >= 2
        for m in re.finditer(r"[A-Za-z][\w+#./&-]*", body):
            word = m.group(0).rstrip(".,/-")
            before = body[:m.start()].rstrip()
            starts = not before or before[-1] in ".!?:"
            named = word[:1].isupper() or re.search(r"[+#\d]|[a-z][A-Z]|\w\.\w", word)
            plain = word[1:].islower()
            if not named or word.lower() in HEADINGS or word.lower() in known:
                continue
            if starts and plain and not is_list:
                continue
            if all(p.lower() in known for p in re.split(r"[./&-]", word) if p):
                continue
            reviews.append((n, word, "not in the original"))
    for tag, rows in (("FAIL", fails), ("REVIEW", list(dict.fromkeys(reviews)))):
        for n, item, why in rows:
            print(f"{tag:<6} line {n}: {item} ({why})")
    print(f"{len(fails)} FAIL, {len(set(reviews))} REVIEW")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
