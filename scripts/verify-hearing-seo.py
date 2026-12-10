#!/usr/bin/env python3
"""Deterministic local quality gate for the hearing content SEO pages.

The script uses only the Python standard library. It serves this repository over
localhost, exercises the public routes, and writes the actual assertion report to
the quality-report path. A failed assertion makes the process exit with 1.

The gate covers the /guides/hearing-test-online-frequency/ tutorial page
(independent HTML, title, meta description, self-referencing canonical, a
40-60 word opening paragraph, key screening facts, a visible FAQ and the
required internal links), the /audiogram-guide/ compatibility entry, the
homepage and related-guide promotion links, the sitemap entry for the new
page, and the robots.txt crawler rules.
"""

from __future__ import annotations

import functools
import hashlib
import html
import re
import sys
import threading
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urljoin, urlsplit


ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "docs/shipsite/changes/hearing-content-seo/quality-report.md"
PRODUCTION_ORIGIN = "https://hearingtest.biz"
HOME_PATH = "/"
GUIDE_PATH = "/guides/hearing-test-online-frequency/"
COMPAT_PATH = "/audiogram-guide/"
GUIDE_PATHS = (
    "/hearing-chart-guide/",
    "/hearing-aid-guide/",
    "/methodology/",
)
PAGE_PATHS = (HOME_PATH, GUIDE_PATH) + GUIDE_PATHS
CRAWLERS = (
    "GPTBot",
    "OAI-SearchBot",
    "ClaudeBot",
    "PerplexityBot",
    "Google-Extended",
)


class PageParser(HTMLParser):
    """Extract the small, SEO-relevant subset of each HTML document."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.description: str | None = None
        self.canonical: str | None = None
        self.links: set[str] = set()
        self.paragraphs: list[str] = []
        self.faq_details: int = 0
        self.seen_h1 = False
        self._in_h1 = False
        self._in_p = False
        self._p_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {name.lower(): value or "" for name, value in attrs}
        if tag.lower() == "title":
            self.in_title = True
        elif tag.lower() == "meta" and attributes.get("name", "").lower() == "description":
            self.description = attributes.get("content", "")
        elif tag.lower() == "link" and "canonical" in attributes.get("rel", "").lower().split():
            self.canonical = attributes.get("href", "")
        elif tag.lower() == "a" and attributes.get("href"):
            self.links.add(attributes["href"])
        elif tag.lower() == "h1":
            self._in_h1 = True
        elif tag.lower() == "p" and self.seen_h1:
            self._in_p = True
            self._p_parts = []
        elif tag.lower() == "details":
            self.faq_details += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False
        elif tag.lower() == "h1":
            self._in_h1 = False
            self.seen_h1 = True
        elif tag.lower() == "p" and self._in_p:
            self.paragraphs.append(" ".join("".join(self._p_parts).split()))
            self._in_p = False
            self._p_parts = []

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        elif self._in_p:
            self._p_parts.append(data)

    @property
    def title(self) -> str:
        return " ".join("".join(self.title_parts).split())


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format: str, *args: object) -> None:
        pass


class Gate:
    def __init__(self) -> None:
        self.assertions: list[dict[str, object]] = []

    def add(self, category: str, name: str, passed: bool, detail: str) -> None:
        self.assertions.append(
            {
                "category": category,
                "name": name,
                "passed": bool(passed),
                "detail": detail,
            }
        )

    @property
    def failures(self) -> list[dict[str, object]]:
        return [item for item in self.assertions if not item["passed"]]


def fetch(url: str) -> tuple[int | None, bytes, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "hearing-seo-quality-gate/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read(), response.geturl()
    except urllib.error.HTTPError as error:
        return error.code, error.read(), str(error)
    except Exception as error:  # The report must still be emitted on connection failures.
        return None, b"", str(error)


def normalized_internal_path(href: str) -> str | None:
    if not href:
        return None
    absolute = urljoin(PRODUCTION_ORIGIN, href)
    parsed = urlsplit(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    if parsed.netloc.lower() not in ("hearingtest.biz", "www.hearingtest.biz"):
        return None
    path = parsed.path or "/"
    if path != "/":
        path = path.rstrip("/") + "/"
    return path


def topic_matches(path: str, title: str, description: str) -> tuple[bool, str]:
    combined = f"{title} {description}".lower()
    if path == "/hearing-chart-guide/":
        matched = "hearing chart" in combined or "audiogram" in combined
        terms = "hearing chart or audiogram"
    elif path == GUIDE_PATH:
        matched = "hearing test online frequency" in combined
        terms = "hearing test online frequency"
    elif path == "/hearing-aid-guide/":
        matched = "hearing aid" in combined or ("otc" in combined and "prescription" in combined)
        terms = "hearing aid or both OTC and prescription"
    elif path == "/methodology/":
        matched = any(
            term in combined
            for term in ("methodology", "screening method", "method works", "accuracy & privacy")
        )
        terms = "methodology or screening method"
    else:
        return False, "no topic rule"
    return matched, terms


def description_facts(description: str) -> tuple[bool, str]:
    lowered = description.lower()
    checks = {
        "free": "free" in lowered,
        "about 3 minutes": "about 3 minutes" in lowered,
        "local in browser": bool(re.search(r"(?:runs?\s+)?(?:locally in (?:your )?browser|browser-local)", lowered)),
        "screening only": "screening only" in lowered,
        "not a diagnosis": "not a diagnosis" in lowered,
    }
    missing = [name for name, passed in checks.items() if not passed]
    return not missing, ("all required facts present" if not missing else "missing: " + ", ".join(missing))


def body_facts(text: str) -> tuple[bool, str]:
    lowered = text.lower()
    checks = {
        "free": "free" in lowered,
        "about 3 minutes": "about 3 minutes" in lowered,
        "local in browser": bool(re.search(r"(?:runs?\s+)?(?:locally in (?:your )?browser|browser-local)", lowered)),
        "screening only": "screening only" in lowered,
        "not a diagnosis": "not a diagnosis" in lowered,
    }
    missing = [name for name, passed in checks.items() if not passed]
    return not missing, ("all required facts present" if not missing else "missing: " + ", ".join(missing))


def parse_robots(text: str) -> list[dict[str, object]]:
    groups: list[dict[str, object]] = []
    agents: list[str] = []
    rules: list[tuple[str, str]] = []

    def flush() -> None:
        nonlocal agents, rules
        if agents:
            groups.append({"agents": agents[:], "rules": rules[:]})
        agents = []
        rules = []

    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            flush()
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if key == "user-agent":
            if rules:
                flush()
            agents.append(value)
        elif key in ("allow", "disallow"):
            rules.append((key, value))
    flush()
    return groups


def robot_allows(groups: list[dict[str, object]], agent: str, request_path: str = "/") -> tuple[bool, str]:
    exact = [group for group in groups if any(str(a).lower() == agent.lower() for a in group["agents"])]
    if exact:
        selected = exact
        source = "exact User-agent group"
    else:
        selected = [group for group in groups if any(str(a) == "*" for a in group["agents"])]
        source = "wildcard User-agent group"

    if not selected:
        return True, "no matching group; crawling is allowed by default"

    applicable: list[tuple[int, str, str]] = []
    for group in selected:
        for rule_name, pattern in group["rules"]:
            if not pattern:
                continue
            if request_path.startswith(pattern):
                applicable.append((len(pattern), rule_name, pattern))
    if not applicable:
        return True, f"{source}; no rule blocks {request_path}"

    longest = max(length for length, _, _ in applicable)
    most_specific = [rule for rule in applicable if rule[0] == longest]
    if any(rule[1] == "allow" for rule in most_specific):
        pattern = most_specific[0][2]
        return True, f"{source}; Allow wins for {pattern}"
    pattern = most_specific[0][2]
    return False, f"{source}; blocked by Disallow: {pattern}"


def md(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def write_report(
    gate: Gate,
    pages: dict[str, dict[str, object]],
    sitemap_rows: list[dict[str, str]],
    sitemap_error: str | None,
    robot_details: dict[str, str],
    command: str,
) -> None:
    passed = len(gate.assertions) - len(gate.failures)
    failed = len(gate.failures)
    status = "PASS" if failed == 0 else "FAIL"
    exit_code = 0 if failed == 0 else 1
    lines = [
        "# Hearing content SEO local quality report",
        "",
        f"- Execution command: `{command}`",
        f"- Result: **{status}**",
        f"- Exit code: `{exit_code}`",
        f"- Assertions: {passed} passed, {failed} failed",
        f"- Local quality gate: **{status}**",
        "",
        "This report is generated by the verification script after each run. PASS is emitted only when every assertion succeeds.",
        "",
        "## Page responses",
        "",
        "| Path | HTTP | Distinct content SHA-256 | Title | Description | Canonical |",
        "|---|---:|---|---|---|---|",
    ]
    for path in PAGE_PATHS:
        page = pages[path]
        lines.append(
            "| `{path}` | {status} | `{digest}` | {title} | {description} | {canonical} |".format(
                path=path,
                status=page.get("status", "not requested"),
                digest=page.get("digest", "unavailable"),
                title=md(page.get("title", "missing")),
                description=md(page.get("description", "missing")),
                canonical=md(page.get("canonical", "missing")),
            )
        )

    lines.extend(["", "## Sitemap assertions", ""])
    if sitemap_error:
        lines.append(f"- Sitemap parse failure: {sitemap_error}")
    else:
        lines.extend(
            [
                "| URL | lastmod | Unique URL |",
                "|---|---|---|",
            ]
        )
        for row in sitemap_rows:
            lines.append(f"| {md(row.get('loc', ''))} | {md(row.get('lastmod', ''))} | {md(row.get('unique', ''))} |")

    lines.extend(["", "## Complete assertion report", "", "| Category | Assertion | Result | Detail |", "|---|---|---|---|"])
    for assertion in gate.assertions:
        lines.append(
            f"| {md(assertion['category'])} | {md(assertion['name'])} | {'PASS' if assertion['passed'] else 'FAIL'} | {md(assertion['detail'])} |"
        )

    lines.extend(["", "## Robots crawler permissions", ""])
    for crawler in CRAWLERS:
        detail = robot_details.get(crawler, "not evaluated")
        result = "PASS" if any(
            assertion["category"] == "robots" and assertion["name"] == crawler and assertion["passed"]
            for assertion in gate.assertions
        ) else "FAIL"
        lines.append(f"- {crawler}: **{result}** — {detail}")

    lines.extend(["", "## Failures", ""])
    if gate.failures:
        for failure in gate.failures:
            lines.append(f"- {failure['category']} / {failure['name']}: {failure['detail']}")
    else:
        lines.append("- None.")
    lines.append("")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    command = "python3 scripts/verify-hearing-seo.py"
    gate = Gate()
    pages: dict[str, dict[str, object]] = {
        path: {"status": "not requested", "digest": "unavailable", "title": "missing", "description": "missing", "canonical": "missing"}
        for path in PAGE_PATHS
    }
    sitemap_rows: list[dict[str, str]] = []
    sitemap_error: str | None = None
    robot_details: dict[str, str] = {}

    handler = functools.partial(QuietHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"

    try:
        parsed_pages: dict[str, PageParser] = {}
        contents: dict[str, bytes] = {}

        for path in PAGE_PATHS:
            status, content, final_url = fetch(base_url + path)
            contents[path] = content
            pages[path]["status"] = status if status is not None else "request failed"
            pages[path]["digest"] = hashlib.sha256(content).hexdigest() if status is not None else "unavailable"
            gate.add("page", f"HTTP 200 for {path}", status == 200, f"status={status}, final_url={final_url}")
            if status == 200:
                parser = PageParser()
                try:
                    parser.feed(content.decode("utf-8"))
                    parsed_pages[path] = parser
                    pages[path]["title"] = parser.title
                    pages[path]["description"] = parser.description or "missing"
                    pages[path]["canonical"] = parser.canonical or "missing"
                except Exception as error:
                    gate.add("page", f"parse {path}", False, str(error))
            else:
                gate.add("page", f"parse {path}", False, "page did not return HTTP 200")

        distinct_pairs = []
        all_distinct = True
        for index, left in enumerate(PAGE_PATHS):
            for right in PAGE_PATHS[index + 1 :]:
                distinct = contents[left] != contents[right]
                all_distinct = all_distinct and distinct
                distinct_pairs.append(f"{left} != {right}: {distinct}")
        gate.add(
            "page",
            "all page responses have distinct content",
            all_distinct,
            "; ".join(distinct_pairs),
        )

        titles = {path: str(pages[path]["title"]) for path in PAGE_PATHS}
        descriptions = {path: str(pages[path]["description"]) for path in PAGE_PATHS}
        gate.add(
            "metadata",
            "titles are unique across all five pages",
            len(set(titles.values())) == len(PAGE_PATHS),
            "; ".join(f"{path}={title}" for path, title in titles.items()),
        )
        gate.add(
            "metadata",
            "descriptions are unique across all five pages",
            len(set(descriptions.values())) == len(PAGE_PATHS),
            "; ".join(f"{path}={description}" for path, description in descriptions.items()),
        )

        for path in PAGE_PATHS[1:]:
            parser = parsed_pages.get(path)
            title = titles[path]
            description = descriptions[path]
            gate.add("metadata", f"title present for {path}", bool(title and title != "missing"), title or "missing")
            gate.add(
                "metadata",
                f"description present for {path}",
                bool(description and description != "missing"),
                description,
            )
            if parser:
                topic_ok, topic_terms = topic_matches(path, title, description)
                gate.add("metadata", f"topic matches {path}", topic_ok, f"expected {topic_terms}")
                facts_ok, facts_detail = description_facts(description)
                gate.add("metadata", f"required facts in description for {path}", facts_ok, facts_detail)

        for path in PAGE_PATHS:
            parser = parsed_pages.get(path)
            raw_canonical = parser.canonical if parser else None
            resolved = urljoin(PRODUCTION_ORIGIN, raw_canonical) if raw_canonical else "missing"
            expected = PRODUCTION_ORIGIN + path
            pages[path]["canonical"] = resolved
            gate.add(
                "canonical",
                f"self-referencing canonical for {path}",
                resolved == expected,
                f"actual={resolved}, expected={expected}",
            )

        guide_parser = parsed_pages.get(GUIDE_PATH)
        guide_text = contents[GUIDE_PATH].decode("utf-8", errors="replace") if GUIDE_PATH in contents else ""
        opening_paragraph = guide_parser.paragraphs[0] if guide_parser and guide_parser.paragraphs else ""
        opening_words = len(opening_paragraph.split())
        gate.add(
            "content",
            f"opening paragraph of {GUIDE_PATH} answers the query in 40-60 words",
            40 <= opening_words <= 60,
            f"words={opening_words}, text={opening_paragraph[:160]!r}",
        )
        guide_facts_ok, guide_facts_detail = body_facts(guide_text)
        gate.add("content", f"key screening facts in {GUIDE_PATH} body", guide_facts_ok, guide_facts_detail)
        guide_faq_count = guide_parser.faq_details if guide_parser else 0
        gate.add("content", f"visible FAQ entries on {GUIDE_PATH}", guide_faq_count >= 2, f"details={guide_faq_count}")

        sitemap_status, sitemap_content, sitemap_final_url = fetch(base_url + "/sitemap.xml")
        gate.add("sitemap", "HTTP 200 for /sitemap.xml", sitemap_status == 200, f"status={sitemap_status}, final_url={sitemap_final_url}")
        if sitemap_status == 200:
            try:
                root = ET.fromstring(sitemap_content)
                namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
                urls = root.findall("sm:url", namespace)
                locations: list[str] = []
                for url_node in urls:
                    loc_node = url_node.find("sm:loc", namespace)
                    lastmod_node = url_node.find("sm:lastmod", namespace)
                    loc = loc_node.text.strip() if loc_node is not None and loc_node.text else ""
                    lastmod = lastmod_node.text.strip() if lastmod_node is not None and lastmod_node.text else ""
                    locations.append(loc)
                    sitemap_rows.append({"loc": loc, "lastmod": lastmod, "unique": "yes" if locations.count(loc) == 1 else "no"})
                gate.add("sitemap", "sitemap URL entries are unique", len(locations) == len(set(locations)), ", ".join(locations))
                sitemap_paths = {normalized_internal_path(loc) for loc in locations} - {None}
                gate.add("sitemap", "sitemap lists the homepage", HOME_PATH in sitemap_paths, f"paths={sorted(sitemap_paths)}")
                gate.add("sitemap", "sitemap lists the new frequency guide", GUIDE_PATH in sitemap_paths, f"paths={sorted(sitemap_paths)}")
                guide_row = next((row for row in sitemap_rows if row.get("loc") == PRODUCTION_ORIGIN + GUIDE_PATH), None)
                guide_lastmod = guide_row.get("lastmod", "") if guide_row else ""
                guide_lastmod_ok = False
                try:
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", guide_lastmod):
                        raise ValueError("expected YYYY-MM-DD")
                    date.fromisoformat(guide_lastmod)
                    guide_lastmod_ok = True
                except ValueError:
                    guide_lastmod_ok = False
                gate.add("sitemap", "new frequency guide sitemap lastmod is a legal YYYY-MM-DD date", guide_lastmod_ok, f"lastmod={guide_lastmod!r}")
                invalid_dates = []
                for row in sitemap_rows:
                    value = row["lastmod"]
                    try:
                        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                            raise ValueError("expected YYYY-MM-DD")
                        date.fromisoformat(value)
                    except ValueError as error:
                        invalid_dates.append(f"{row['loc']}={value} ({error})")
                gate.add("sitemap", "every lastmod is a legal YYYY-MM-DD date", not invalid_dates, "; ".join(invalid_dates) if invalid_dates else "all five dates are valid")
            except Exception as error:
                sitemap_error = str(error)
                gate.add("sitemap", "parse sitemap.xml", False, sitemap_error)

        compat_status, compat_content, compat_final_url = fetch(base_url + COMPAT_PATH)
        gate.add("compat", "HTTP 200 for /audiogram-guide/", compat_status == 200, f"status={compat_status}, final_url={compat_final_url}")
        compat_links: set[str] = set()
        if compat_status == 200:
            compat_parser = PageParser()
            compat_parser.feed(compat_content.decode("utf-8", errors="replace"))
            compat_links = {normalized_internal_path(href) for href in compat_parser.links} - {None}
            compat_canonical = urljoin(PRODUCTION_ORIGIN, compat_parser.canonical) if compat_parser.canonical else "missing"
            gate.add(
                "compat",
                "/audiogram-guide/ is distinct from the homepage",
                compat_content != contents[HOME_PATH],
                f"compat_digest={hashlib.sha256(compat_content).hexdigest() if compat_content else 'unavailable'}",
            )
            gate.add(
                "compat",
                "/audiogram-guide/ canonical points to /hearing-chart-guide/",
                compat_canonical == PRODUCTION_ORIGIN + "/hearing-chart-guide/",
                f"actual={compat_canonical}",
            )
            gate.add(
                "compat",
                "/audiogram-guide/ serves the hearing-chart-guide content",
                compat_content == contents.get("/hearing-chart-guide/"),
                "content identical to /hearing-chart-guide/",
            )
        else:
            gate.add("compat", "/audiogram-guide/ is distinct from the homepage", False, "page did not return HTTP 200")
            gate.add("compat", "/audiogram-guide/ canonical points to /hearing-chart-guide/", False, "page did not return HTTP 200")
            gate.add("compat", "/audiogram-guide/ serves the hearing-chart-guide content", False, "page did not return HTTP 200")

        internal_links = {
            path: {normalized_internal_path(href) for href in parsed_pages[path].links} - {None}
            if path in parsed_pages
            else set()
            for path in PAGE_PATHS
        }
        internal_links[COMPAT_PATH] = compat_links
        for path in PAGE_PATHS[1:]:
            gate.add("links", f"{path} links back to home", HOME_PATH in internal_links[path], f"internal links={sorted(internal_links[path])}")

        mutual = {
            "/hearing-chart-guide/": ("/hearing-aid-guide/", "/methodology/"),
            "/hearing-aid-guide/": ("/hearing-chart-guide/", "/methodology/"),
            "/methodology/": ("/hearing-chart-guide/", "/hearing-aid-guide/"),
        }
        for source, targets in mutual.items():
            for target in targets:
                gate.add("links", f"{source} links to {target}", target in internal_links[source], f"internal links={sorted(internal_links[source])}")
        for path in PAGE_PATHS[1:]:
            related = [other for other in PAGE_PATHS[1:] if other != path and other in internal_links[path]]
            gate.add("links", f"{path} links to at least one related page", bool(related), ", ".join(related) if related else "no related page link")

        gate.add("links", "home body links to the new frequency guide", GUIDE_PATH in internal_links[HOME_PATH], f"home internal links={sorted(internal_links[HOME_PATH])}")
        gate.add("links", "new frequency guide links back to home", HOME_PATH in internal_links[GUIDE_PATH], f"internal links={sorted(internal_links[GUIDE_PATH])}")
        guide_siblings = [target for target in (COMPAT_PATH, "/hearing-aid-guide/") if target in internal_links[GUIDE_PATH]]
        gate.add("links", "new frequency guide links to an audiogram or hearing-aid guide", bool(guide_siblings), ", ".join(guide_siblings) if guide_siblings else "no sibling guide link")
        promotion_pages = (HOME_PATH, COMPAT_PATH, "/hearing-aid-guide/", "/methodology/")
        promotion_hits = [path for path in promotion_pages if GUIDE_PATH in internal_links.get(path, set())]
        for path in promotion_pages:
            gate.add("links", f"{path} body links to the new frequency guide", GUIDE_PATH in internal_links.get(path, set()), f"internal links={sorted(internal_links.get(path, set()))}")
        gate.add("links", "at least three promotion pages link to the new frequency guide", len(promotion_hits) >= 3, f"pages linking={promotion_hits}")

        for path in PAGE_PATHS:
            parser = parsed_pages.get(path)
            text = content = contents[path].decode("utf-8", errors="replace") if path in contents else ""
            del content
            lowered = text.lower()
            medical = "medical disclaimer" in lowered
            screening = "screening only" in lowered
            diagnosis = "not a diagnosis" in lowered
            gate.add(
                "disclaimer",
                f"medical disclaimer and screening-only notice on {path}",
                medical and screening and diagnosis,
                f"medical_disclaimer={medical}, screening_only={screening}, not_a_diagnosis={diagnosis}",
            )

        robots_status, robots_content, robots_final_url = fetch(base_url + "/robots.txt")
        gate.add("robots", "HTTP 200 for /robots.txt", robots_status == 200, f"status={robots_status}, final_url={robots_final_url}")
        if robots_status == 200:
            try:
                groups = parse_robots(robots_content.decode("utf-8"))
                for crawler in CRAWLERS:
                    allowed, detail = robot_allows(groups, crawler)
                    robot_details[crawler] = detail
                    gate.add("robots", crawler, allowed, detail)
            except Exception as error:
                for crawler in CRAWLERS:
                    robot_details[crawler] = f"parse failure: {error}"
                    gate.add("robots", crawler, False, robot_details[crawler])
        else:
            for crawler in CRAWLERS:
                robot_details[crawler] = "robots.txt was not served successfully"
                gate.add("robots", crawler, False, robot_details[crawler])
    except Exception as error:
        gate.add("gate", "unexpected verifier error", False, repr(error))
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)

    write_report(gate, pages, sitemap_rows, sitemap_error, robot_details, command)

    if gate.failures:
        print(f"Hearing SEO quality gate: FAIL ({len(gate.failures)} failed assertion(s))", file=sys.stderr)
        for failure in gate.failures:
            print(f"- {failure['category']} / {failure['name']}: {failure['detail']}", file=sys.stderr)
        return 1

    print(f"Hearing SEO quality gate: PASS ({len(gate.assertions)} assertions)")
    print(f"Report: {REPORT_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
