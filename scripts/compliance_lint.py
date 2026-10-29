#!/usr/bin/env python3
"""CR-06, CR-18: chặn thuật ngữ khuyến nghị, kiểm tra disclaimer."""
import re
import sys

from bs4 import BeautifulSoup

from vfi_common import ROOT, cfg, iter_files, load_yaml, new_run_id, write_log

LINT_OFF_MD = re.compile(r"<!--\s*lint:off\s*-->.*?<!--\s*lint:on\s*-->", re.S)


def compile_terms(terms: dict):
    return [(re.compile(t["pattern"], 0 if t.get("case_sensitive") else re.I),
             t.get("replace", "(xóa)")) for t in terms["banned"]]


def scan_text(text: str, pats, rel, sink: list) -> None:
    for n, line in enumerate(text.splitlines(), 1):
        for rx, rep in pats:
            for m in rx.finditer(line):
                sink.append(f"{rel}:{n}: '{m.group(0)}' → {rep}")


def check_disclaimer(soup, d: dict, rel, sink: list):
    node = soup.select_one(", ".join(d["selectors"]))
    if node is None:
        node = soup.select_one(", ".join(d["legacy_selectors"]))
        if node is None:
            sink.append(f"{rel}: không có disclaimer")
            return None
        sink.append(f"{rel}: disclaimer dạng cũ → cần <section id=\"disclaimer\">")
    txt = node.get_text(" ", strip=True)
    for ph in d["required_phrases"]:
        if not re.search(ph, txt, re.I):
            sink.append(f"{rel}: disclaimer thiếu nội dung /{ph}/")
    return node


def main() -> None:
    c, run_id = cfg(), new_run_id()
    terms = load_yaml(c["compliance"]["terms"])
    pats = compile_terms(terms)
    dmode = c["compliance"].get("disclaimer_mode", "fail")
    tmode = c["compliance"].get("terms_mode", "fail")
    attr = terms.get("whitelist_attr", "data-lint")
    rendered = set(iter_files(c["html"]["render_targets"], (".html",)))
    errors, warnings = [], []
    terms_sink = errors if tmode == "fail" else warnings
    disc_sink = errors if dmode == "fail" else warnings

    for f in iter_files(c["html"]["lint_targets"], (".html", ".md")):
        rel = f.relative_to(ROOT)
        raw = f.read_text(encoding="utf-8")
        if f.suffix.lower() == ".md":
            scan_text(LINT_OFF_MD.sub("", raw), pats, rel, terms_sink)
            continue
        soup = BeautifulSoup(raw, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        for tag in soup.select(f'[{attr}="off"]'):
            tag.decompose()
        if f in rendered:
            node = check_disclaimer(soup, terms["disclaimer"], rel, disc_sink)
            if node is not None:
                node.decompose()
        scan_text(soup.get_text("\n"), pats, rel, terms_sink)

    payload = {"errors": errors, "warnings": warnings}
    if tmode != "fail":
        payload["spec_deviation"] = f"terms_mode={tmode} (spec rc2: fail)"
    if dmode != "fail":
        payload["disclaimer_spec_deviation"] = f"disclaimer_mode={dmode} (spec rc2: fail)"
    log = write_log("compliance", run_id, payload)
    for w in warnings:
        print("  [WARN]", w)
    if tmode != "fail" or dmode != "fail":
        print(f"  [SPEC DEVIATION] terms_mode={tmode}, disclaimer_mode={dmode} (S1 tạm chấp nhận)")
    if errors:
        print("[FAIL COMPLIANCE]")
        print("\n".join(f"  - {e}" for e in errors))
        sys.exit(1)
    print("[PASS COMPLIANCE] →", log)


if __name__ == "__main__":
    main()
