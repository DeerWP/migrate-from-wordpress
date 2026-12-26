"""Opens old addresses on the new site and reports the ones that do not arrive.

Usage: python3 scripts/check_redirects.py old-urls.txt https://new-site.example.com

old-urls.txt has one address per line. Only the path is used, so this works on a
temporary domain before you change the DNS.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

WORKERS = 4  # Gentle on a small server.
TIMEOUT_SECONDS = 20


class CountRedirects(HTTPRedirectHandler):
    def __init__(self):
        self.hops = 0

    def redirect_request(self, *args):
        self.hops += 1
        return super().redirect_request(*args)


def visit(site, old_url):
    """Returns (old path, problem or None)."""
    parts = urlsplit(old_url)
    path = parts.path or "/"
    counter = CountRedirects()
    request = Request(site.rstrip("/") + path, headers={"user-agent": "deerwp-redirect-check"})
    try:
        with build_opener(counter).open(request, timeout=TIMEOUT_SECONDS) as response:
            landed = urlsplit(response.url).path or "/"
    except HTTPError as error:
        error.close()
        return path, f"status {error.code}"
    except (URLError, TimeoutError) as error:
        return path, f"no answer ({getattr(error, 'reason', error)})"
    if landed == "/" and path != "/":
        return path, "lands on the home page"
    if counter.hops > 1:
        return path, f"{counter.hops} redirects in a row, ends at {landed}"
    return path, None


def main():
    if len(sys.argv) != 3:
        sys.exit("Usage: python3 scripts/check_redirects.py old-urls.txt https://new-site.example.com")
    try:
        with open(sys.argv[1], encoding="utf-8") as file:
            urls = list(dict.fromkeys(line.strip() for line in file if line.strip()))
    except OSError as error:
        sys.exit(f"Cannot read the list: {error}")
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda url: visit(sys.argv[2], url), urls))
    problems = [(path, problem) for path, problem in results if problem]
    for path, problem in problems:
        print(f"{path}  {problem}")
    print(f"{len(urls) - len(problems)} of {len(urls)} addresses arrive")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
