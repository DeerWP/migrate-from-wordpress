"""Reads a WordPress export file and lists what to fix before importing it into DeerWP.

Usage: python3 scripts/check_export.py export.xml [--urls old-urls.txt]

The file stays on your computer. --urls saves the public address of every published
product, post and page, for scripts/check_redirects.py.
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

MAX_IMPORT_BYTES = 200 * 1024 * 1024
SUPPORTED_PRODUCT_TYPES = {"simple", "variable"}
PUBLIC_TYPES = {"product", "post", "page"}
# Shortcodes the importer converts, and WooCommerce pages DeerWP already has built in.
HANDLED_SHORTCODES = {
    "elementor-template", "contact-form-7", "woocommerce_cart", "woocommerce_checkout", "woocommerce_my_account",
}
# Plugin shortcodes have a dash or underscore in the name; plain [words] in a text are ignored.
SHORTCODE = re.compile(r"\[([a-z][a-z0-9]*[_-][a-z0-9_-]+|products?)(?=[\s\]])")
SAMPLES = 5


def local(tag):
    return tag.rsplit("}", 1)[-1]


def read_items(path):
    """Yields one dict per <item>, freeing memory as it goes."""
    for _, node in ET.iterparse(path):
        if local(node.tag) != "item":
            continue
        item = {"meta": {}, "terms": defaultdict(list), "content": ""}
        for child in node:
            name = local(child.tag)
            if name == "postmeta":
                pair = {local(c.tag): c.text or "" for c in child}
                item["meta"].setdefault(pair.get("meta_key", ""), pair.get("meta_value", ""))
            elif name == "category":
                item["terms"][child.get("domain")].append(child.get("nicename"))
            elif name == "encoded" and "content" in child.tag:
                item["content"] = child.text or ""
            elif name in ("title", "link", "post_id", "post_name", "post_parent", "post_type", "status"):
                item[name] = (child.text or "").strip()
        node.clear()
        yield item


def label(item):
    return item.get("title") or f"#{item.get('post_id', '?')}"


def check(items):
    """Returns (counts by type, problems as {message: [labels]}, public URLs, languages)."""
    counts, languages = Counter(), Counter()
    problems, skus, urls = defaultdict(list), defaultdict(list), []
    products, variations, parents_with_variations = {}, [], set()

    for item in items:
        kind = item.get("post_type", "")
        if item.get("status") in ("trash", "auto-draft"):
            continue
        counts[kind] += 1
        name, meta = label(item), item["meta"]
        languages.update(item["terms"].get("language", []))

        if kind in PUBLIC_TYPES:
            if item.get("status") == "publish":
                if "?" in item.get("link", ""):
                    problems["Address like ?p=123 cannot be redirected; fix links that point to it"].append(name)
                elif item.get("link"):
                    urls.append(item["link"])
            if "[vc_row" in item["content"]:
                problems["Built with WPBakery: only the text is imported, rebuild the layout"].append(name)
            else:
                for tag in sorted(set(SHORTCODE.findall(item["content"])) - HANDLED_SHORTCODES):
                    problems[f"Plugin shortcode [{tag}] will not display; re-enter that part"].append(name)

        if kind == "product":
            product_type = (item["terms"].get("product_type") or ["simple"])[0]
            products[item.get("post_id")] = (name, product_type)
            if product_type not in SUPPORTED_PRODUCT_TYPES:
                problems[f"Product type '{product_type}' is not imported"].append(name)
            elif product_type == "simple" and not meta.get("_regular_price"):
                problems["No price: shoppers will see 'Contact us'"].append(name)
        elif kind == "product_variation":
            parents_with_variations.add(item.get("post_parent"))
            variations.append((item.get("post_parent"), name))
            if not meta.get("_regular_price"):
                problems["No price: shoppers will see 'Contact us'"].append(name)
        if kind in ("product", "product_variation") and meta.get("_sku"):
            skus[meta["_sku"]].append(name)

    for post_id, (name, product_type) in products.items():
        if product_type == "variable" and post_id not in parents_with_variations:
            problems["Variable product without variations in the file"].append(name)
    for parent, name in variations:
        if parent not in products:
            problems["Variation without its parent product in the file"].append(name)
    for sku, names in skus.items():
        if len(names) > 1:
            problems["SKU used more than once"].append(f"{sku} ({', '.join(names)})")
    if counts["shop_coupon"]:
        problems["Coupons are not imported; create them again in DeerWP"].append(f"{counts['shop_coupon']} coupons")
    if counts["shop_order"]:
        problems["Orders need the WooCommerce orders file to keep their line items"].append(f"{counts['shop_order']} orders")
    if len(languages) > 1:
        problems["Several languages: one import takes one language"].append(", ".join(sorted(languages)))
    return counts, dict(problems), urls


def main():
    parser = argparse.ArgumentParser(description="Check a WordPress export before importing it into DeerWP.")
    parser.add_argument("export", help="the .xml file from Tools > Export")
    parser.add_argument("--urls", metavar="FILE", help="save the published addresses to FILE")
    args = parser.parse_args()

    try:
        size = os.path.getsize(args.export)
        counts, problems, urls = check(read_items(args.export))
    except OSError as error:
        sys.exit(f"Cannot read the file: {error}")
    except ET.ParseError as error:
        sys.exit(f"Not a complete WordPress export ({error}). Export it again.")
    if not counts:
        sys.exit("No content found. Use the .xml file from Tools > Export in WordPress.")

    print("In the file")
    for kind, count in counts.most_common():
        print(f"  {count:>6}  {kind}")
    if size > MAX_IMPORT_BYTES:
        problems["The file is over 200 MB; export one content type at a time"] = [f"{size // 1024 ** 2} MB"]
    print("\nTo review" if problems else "\nNothing to review")
    for message, names in sorted(problems.items()):
        more = f" and {len(names) - SAMPLES} more" if len(names) > SAMPLES else ""
        print(f"  {message} ({len(names)})\n      {'; '.join(names[:SAMPLES])}{more}")
    if args.urls:
        with open(args.urls, "w", encoding="utf-8") as file:
            file.write("".join(f"{url}\n" for url in urls))
        print(f"\nSaved {len(urls)} addresses to {args.urls}")


if __name__ == "__main__":
    main()
