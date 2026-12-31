#!/usr/bin/env python3
"""Deterministic local quality gate for the hearing content SEO pages.

The script uses only the Python standard library. It serves this repository over
localhost, exercises the public routes, and writes the actual assertion report to
the quality-report path. A failed assertion makes the process exit with 1.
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
NEW_PATHS = (
    "/hearing-chart-guide/",
    "/hearing-age-test/",
    "/hearing-aid-guide/",
    "/methodology/",
)
FREQUENCY_PATH = "/guides/hearing-test-online-frequency/"
AUDIOMETRY_PATH = "/audiometry-online/"
COMPATIBILITY_PATH = "/audiogram-guide/"
CANONICAL_SELF_PATHS = (HOME_PATH,) + NEW_PATHS + (FREQUENCY_PATH, AUDIOMETRY_PATH)
SITEMAP_PATHS = (HOME_PATH,) + NEW_PATHS + (FREQUENCY_PATH, "/guides/ear-test/", "/guides/hearing-test-free/", "/guides/horetest/",
                 "/guides/online-hearing-test-with-audiogram/", "/guides/hearing-test-at-home/", "/guides/hearing-screening-online/", "/home-hearing-test/",
                 "/free-hearing-test-near-me/", "/newborn-hearing-test/", "/pediatric-hearing-test/", "/guides/auditory-test-online/", "/left-right-ear-hearing-test/", "/high-frequency-hearing-test/", AUDIOMETRY_PATH)
PAGE_PATHS = CANONICAL_SELF_PATHS + (COMPATIBILITY_PATH,)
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
        self.first_paragraph_parts: list[str] = []
        self.in_first_paragraph = False
        self.first_paragraph_done = False
        self.faq_details = 0
        self.faq_summaries = 0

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
        elif tag.lower() == "p" and not self.first_paragraph_done and "eyebrow" not in attributes.get("class", ""):
            self.in_first_paragraph = True
        elif tag.lower() == "details":
            self.faq_details += 1
        elif tag.lower() == "summary":
            self.faq_summaries += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False
        elif tag.lower() == "p" and self.in_first_paragraph:
            self.in_first_paragraph = False
            self.first_paragraph_done = True

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        elif self.in_first_paragraph:
            self.first_paragraph_parts.append(data)

    @property
    def title(self) -> str:
        return " ".join("".join(self.title_parts).split())

    @property
    def first_paragraph(self) -> str:
        return " ".join("".join(self.first_paragraph_parts).split())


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
    elif path == "/hearing-age-test/":
        matched = "hearing age" in combined
        terms = "hearing age"
    elif path == "/hearing-aid-guide/":
        matched = "hearing aid" in combined or ("otc" in combined and "prescription" in combined)
        terms = "hearing aid or both OTC and prescription"
    elif path == FREQUENCY_PATH:
        matched = "hearing test online frequency" in combined
        terms = "hearing test online frequency"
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
        "local in browser": bool(re.search(r"(?:runs?\s+(?:entirely\s+)?(?:locally\s+in|in)\s+(?:your\s+)?browser|locally in (?:your )?browser)", lowered)),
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

        titles = {path: str(pages[path]["title"]) for path in CANONICAL_SELF_PATHS}
        descriptions = {path: str(pages[path]["description"]) for path in CANONICAL_SELF_PATHS}
        gate.add(
            "metadata",
            "canonical page titles are unique",
            len(set(titles.values())) == len(CANONICAL_SELF_PATHS),
            "; ".join(f"{path}={title}" for path, title in titles.items()),
        )
        gate.add(
            "metadata",
            "canonical page descriptions are unique",
            len(set(descriptions.values())) == len(CANONICAL_SELF_PATHS),
            "; ".join(f"{path}={description}" for path, description in descriptions.items()),
        )

        for path in NEW_PATHS + (FREQUENCY_PATH,):
            parser = parsed_pages.get(path)
            title = titles[path] if path in titles else str(pages[path]["title"])
            description = descriptions[path] if path in descriptions else str(pages[path]["description"])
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

        frequency_parser = parsed_pages.get(FREQUENCY_PATH)
        frequency_text = contents.get(FREQUENCY_PATH, b"").decode("utf-8", errors="replace") if FREQUENCY_PATH in contents else ""
        frequency_lower = frequency_text.lower()
        first_paragraph = frequency_parser.first_paragraph if frequency_parser else ""
        first_word_count = len(re.findall(r"[A-Za-z0-9]+", first_paragraph))
        gate.add(
            "frequency",
            "frequency page first paragraph has 40-60 English words",
            40 <= first_word_count <= 60,
            f"words={first_word_count}, paragraph={first_paragraph[:160]}",
        )
        gate.add(
            "frequency",
            "frequency page first paragraph answers frequency and hearing test",
            bool(first_paragraph and "frequency" in first_paragraph.lower() and "hearing test" in first_paragraph.lower()),
            first_paragraph[:160],
        )
        frequency_body_facts = {
            "free": "free" in frequency_lower,
            "about 3 minutes": "about 3 minutes" in frequency_lower,
            "runs entirely in browser": "runs entirely in your browser" in frequency_lower,
            "screening only": "screening only" in frequency_lower,
            "not a diagnosis": "not a diagnosis" in frequency_lower,
        }
        missing_frequency_facts = [name for name, present in frequency_body_facts.items() if not present]
        gate.add(
            "frequency",
            "frequency page contains key screening facts",
            not missing_frequency_facts,
            "all required facts present" if not missing_frequency_facts else "missing: " + ", ".join(missing_frequency_facts),
        )
        gate.add(
            "frequency",
            "frequency page has visible FAQ entries",
            frequency_lower.count("<details") >= 2 and frequency_lower.count("<summary") >= 2,
            f"details={frequency_lower.count('<details')}, summaries={frequency_lower.count('<summary')}",
        )

        for path in PAGE_PATHS:
            parser = parsed_pages.get(path)
            raw_canonical = parser.canonical if parser else None
            resolved = urljoin(PRODUCTION_ORIGIN, raw_canonical) if raw_canonical else "missing"
            if path == COMPATIBILITY_PATH:
                expected = PRODUCTION_ORIGIN + "/hearing-chart-guide/"
                assertion_name = f"compatibility canonical for {path}"
            else:
                expected = PRODUCTION_ORIGIN + path
                assertion_name = f"self-referencing canonical for {path}"
            pages[path]["canonical"] = resolved
            gate.add(
                "canonical",
                assertion_name,
                resolved == expected,
                f"actual={resolved}, expected={expected}",
            )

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
                actual_sitemap_paths: set[str] = set()
                for location in locations:
                    path = urlsplit(location).path or "/"
                    if path != "/":
                        path = path.rstrip("/") + "/"
                    actual_sitemap_paths.add(path)
                expected_sitemap_paths = set(SITEMAP_PATHS)
                gate.add("sitemap", "sitemap contains exactly the expected URL entries", len(urls) == len(SITEMAP_PATHS), f"entries={len(urls)}")
                gate.add("sitemap", "sitemap URLs are unique", len(locations) == len(set(locations)), ", ".join(locations))
                gate.add("sitemap", "sitemap URL set equals the canonical URLs", actual_sitemap_paths == expected_sitemap_paths, f"actual={sorted(actual_sitemap_paths)}, expected={sorted(expected_sitemap_paths)}")
                gate.add("sitemap", "sitemap lists frequency guide URL", FREQUENCY_PATH in actual_sitemap_paths, f"paths={sorted(actual_sitemap_paths)}")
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

        internal_links = {
            path: {normalized_internal_path(href) for href in parsed_pages[path].links} - {None}
            if path in parsed_pages
            else set()
            for path in PAGE_PATHS
        }
        for path in NEW_PATHS:
            gate.add("links", f"home links to {path}", path in internal_links[HOME_PATH], f"home internal links={sorted(internal_links[HOME_PATH])}")
        for path in NEW_PATHS:
            gate.add("links", f"{path} links back to home", HOME_PATH in internal_links[path], f"internal links={sorted(internal_links[path])}")
        gate.add("links", "home links to frequency guide", FREQUENCY_PATH in internal_links[HOME_PATH], f"home internal links={sorted(internal_links[HOME_PATH])}")
        gate.add("links", "frequency guide links back to home", HOME_PATH in internal_links[FREQUENCY_PATH], f"internal links={sorted(internal_links[FREQUENCY_PATH])}")

        for path in [HOME_PATH, COMPATIBILITY_PATH, "/hearing-aid-guide/", "/methodology/"]:
            gate.add("links", f"{path} links to frequency guide", FREQUENCY_PATH in internal_links[path], f"internal links={sorted(internal_links[path])}")

        frequency_related = [other for other in NEW_PATHS if other in internal_links[FREQUENCY_PATH]]
        gate.add("links", "frequency guide links to at least one related page", bool(frequency_related), ", ".join(frequency_related) if frequency_related else "no related page link")

        mutual = {
            "/hearing-chart-guide/": ("/hearing-aid-guide/", "/methodology/"),
            "/hearing-aid-guide/": ("/hearing-chart-guide/", "/methodology/"),
            "/methodology/": ("/hearing-chart-guide/", "/hearing-aid-guide/"),
        }
        for source, targets in mutual.items():
            for target in targets:
                gate.add("links", f"{source} links to {target}", target in internal_links[source], f"internal links={sorted(internal_links[source])}")
        for path in NEW_PATHS:
            related = [other for other in NEW_PATHS if other != path and other in internal_links[path]]
            gate.add("links", f"{path} links to at least one related page", bool(related), ", ".join(related) if related else "no related page link")

        compatibility_parser = parsed_pages.get(COMPATIBILITY_PATH)
        compatibility_text = contents.get(COMPATIBILITY_PATH, b"").decode("utf-8", errors="replace") if COMPATIBILITY_PATH in contents else ""
        gate.add(
            "compatibility",
            "HTTP 200 for /audiogram-guide/",
            pages[COMPATIBILITY_PATH]["status"] == 200,
            f"status={pages[COMPATIBILITY_PATH]['status']}",
        )
        gate.add(
            "compatibility",
            "/audiogram-guide/ has its own HTML",
            bool(compatibility_text) and COMPATIBILITY_PATH in contents and contents[HOME_PATH] != contents[COMPATIBILITY_PATH],
            f"compatibility content length={len(compatibility_text)}",
        )
        if compatibility_parser:
            expected_compatibility_canonical = PRODUCTION_ORIGIN + "/hearing-chart-guide/"
            gate.add(
                "compatibility",
                "/audiogram-guide/ canonical points to hearing chart guide",
                compatibility_parser.canonical == expected_compatibility_canonical,
                f"actual={compatibility_parser.canonical}, expected={expected_compatibility_canonical}",
            )
            gate.add(
                "compatibility",
                "/audiogram-guide/ has a title",
                bool(compatibility_parser.title),
                compatibility_parser.title,
            )
        else:
            gate.add("compatibility", "/audiogram-guide/ parses", False, "page did not parse")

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
