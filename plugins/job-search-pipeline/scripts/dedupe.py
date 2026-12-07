#!/usr/bin/env python3
"""Recency window and duplicate verdicts for job postings. The model never decides these by eye.

The jobs and inbox records already in HQ are summarised once per run into known.json; every
candidate is then checked against it, and NEW candidates are added so later searches in the same
run see them too.

Usage:
  python3 dedupe.py known <records.jsonl> [--out known.json]
      records.jsonl: one line per HQ jobs/inbox doc: {"id", "source_id", "company", "title", "location"}
  python3 dedupe.py check --known known.json [--lookback 4] < candidates.jsonl
      candidates: {"id", "company", "title", "location" (full text, every place), "posted": "YYYY-MM-DD"}
      prints per line: NEW <id> | KNOWN <id> | DUPKEY <id> | OLD <id> <date> | BADLINE ..., then TIME <utc>
  python3 dedupe.py precheck --known known_jobs.json [--max-age 7] < inbox.jsonl
      score stage: inbox lines {"id", "company", "title", "location", "posted", "source"}; prints KEEP or
      DROP <id> | <reason> (too old, or duplicate of a saved job or an earlier inbox record). Jobs the user added
      by hand (source "manual" or "linkedin-paste") are never dropped for age.
  python3 dedupe.py keys "Company" "Title" "Location"

Two duplicate keys per posting: company + title (without seniority words and gender tags) + either the first
city or the set of places in any order. A match on either key is a duplicate.
"""
import argparse
import datetime as dt
import json
import re
import sys

REGIONS = {
    "turkiye", "türkiye", "turkey", "germany", "deutschland", "ireland", "republic of ireland",
    "united kingdom", "uk", "england", "scotland", "wales", "spain", "france", "netherlands", "italy",
    "poland", "portugal", "austria", "switzerland", "belgium", "luxembourg", "sweden", "denmark",
    "norway", "finland", "romania", "czechia", "czech republic", "hungary", "greece", "bulgaria",
    "croatia", "serbia", "estonia", "latvia", "lithuania", "slovakia", "slovenia", "cyprus", "malta",
    "europe", "emea", "eu", "eea", "united states", "usa", "us", "canada", "mexico", "brazil",
    "india", "singapore", "australia", "new zealand", "japan", "uae", "united arab emirates",
    "saudi arabia", "qatar", "israel", "south africa", "worldwide", "global", "anywhere", "americas",
    "apac", "latam",
}
SENIORITY = re.compile(r"\b(senior|sr|junior|jr|lead|principal|staff|head|intern|trainee)\b")
TAGS = re.compile(r"\((?:m|f|w|d|x|all genders?)(?:\s*/\s*(?:m|f|w|d|x))*\)", re.I)
HAND_ADDED = {"manual", "linkedin-paste", "logged"}


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w ]", " ", (s or "").lower())).strip()


def norm_title(t):
    return norm(SENIORITY.sub(" ", TAGS.sub(" ", (t or "").lower())))


def places(loc):
    s = (loc or "").lower().split("·")[0]
    parts = re.split(r"[,;/()|+&]|\s-\s|\b(?:or|also|and)\b", s)
    toks = {norm(re.sub(r"\b(?:remote|hybrid|on-?site|only|in)\b", " ", p)) for p in parts}
    toks.discard("")
    cities = {t for t in toks if t not in REGIONS}
    return "+".join(sorted(cities or toks))


def first_city(loc):
    return norm(re.split(r"[,;/(|·]", loc or "")[0])


def keys(company, title, loc):
    base = norm(company) + "|" + norm_title(title) + "|"
    return {"c:" + base + first_city(loc), "p:" + base + places(loc)}


def read_lines(stream):
    for line in stream:
        line = line.strip()
        if line:
            yield line


def cmd_known(a):
    ids, ks = set(), set()
    with open(a.records, encoding="utf-8") as f:
        for line in read_lines(f):
            r = json.loads(line)
            ids.add(str(r["id"]))
            if r.get("source_id"):
                ids.add(str(r["source_id"]))
            if r.get("company") and r.get("title"):
                ks |= keys(r["company"], r["title"], r.get("location", ""))
    json.dump({"ids": sorted(ids), "keys": sorted(ks)}, open(a.out, "w", encoding="utf-8"))
    print(f"KNOWN {len(ids)} ids, {len(ks)} keys -> {a.out}")


def cmd_check(a):
    k = json.load(open(a.known, encoding="utf-8"))
    ids, known = set(k["ids"]), set(k["keys"])
    cutoff = dt.date.today() - dt.timedelta(days=a.lookback)
    for line in read_lines(sys.stdin):
        try:
            j = json.loads(line)
            i = str(j["id"]).strip()
            posted = dt.date.fromisoformat(str(j["posted"]).strip()[:10])
            ks = keys(j["company"], j["title"], j["location"])
        except Exception as e:  # noqa: BLE001
            print("BADLINE", repr(e), line[:100])
            continue
        if posted < cutoff:
            print("OLD", i, posted.isoformat())
        elif i in ids:
            print("KNOWN", i)
        elif ks & known:
            print("DUPKEY", i)
        else:
            ids.add(i)
            known |= ks
            print("NEW", i)
    json.dump({"ids": sorted(ids), "keys": sorted(known)}, open(a.known, "w", encoding="utf-8"))
    print("TIME", dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))


def cmd_precheck(a):
    known = set(json.load(open(a.known, encoding="utf-8"))["keys"])
    cutoff = dt.date.today() - dt.timedelta(days=a.max_age)
    for line in read_lines(sys.stdin):
        r = json.loads(line)
        try:
            posted = dt.date.fromisoformat(str(r.get("posted", ""))[:10])
        except ValueError:
            posted = None
        ks = keys(r.get("company", ""), r.get("title", ""), r.get("location", ""))
        if posted and posted < cutoff and r.get("source") not in HAND_ADDED:
            print("DROP", r["id"], "| posted", posted, f"(older than {a.max_age} days)")
        elif ks & known:
            print("DROP", r["id"], "| duplicate of a saved job or an earlier inbox record")
        else:
            print("KEEP", r["id"])
        known |= ks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    kn = sub.add_parser("known")
    kn.add_argument("records")
    kn.add_argument("--out", default="known.json")
    c = sub.add_parser("check")
    c.add_argument("--known", required=True)
    c.add_argument("--lookback", type=int, default=4)
    p = sub.add_parser("precheck")
    p.add_argument("--known", required=True)
    p.add_argument("--max-age", type=int, default=7)
    k = sub.add_parser("keys")
    k.add_argument("company")
    k.add_argument("title")
    k.add_argument("location")
    a = ap.parse_args()
    if a.cmd == "keys":
        print("\n".join(sorted(keys(a.company, a.title, a.location))))
    else:
        {"known": cmd_known, "check": cmd_check, "precheck": cmd_precheck}[a.cmd](a)


if __name__ == "__main__":
    main()
