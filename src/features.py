"""Características lexicais, sem consultas de rede."""
import ipaddress
from pathlib import Path
from urllib.parse import urlsplit

import tldextract

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models" / "detector.joblib"
PSL = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
NAMES = ("url_len", "host_len", "path_len", "query_len", "subdomains",
         "digits", "digit_ratio", "hyphens", "dots", "at_signs", "ip_host")


def parse(url):
    url = url.strip()
    parts = urlsplit(url)
    host = (parts.hostname or "").lower().rstrip(".")
    if parts.port is not None and parts.port == 0:
        raise ValueError("Porta inv?lida.")
    if parts.scheme not in ("http", "https") or not host or any(c.isspace() for c in host):
        raise ValueError("Esperado URL completo com http:// ou https:// e um servidor.")
    try:
        group = str(ipaddress.ip_address(host))
        depth = 0
        ip = 1
    except ValueError:
        host_ascii = host.encode("idna").decode("ascii")
        ext = PSL.extract_str(host_ascii)
        if ext.top_domain_under_public_suffix:
            group = ext.top_domain_under_public_suffix
            depth = len(ext.subdomain.split(".")) if ext.subdomain else 0
        else:
            labels = host_ascii.split(".")
            group = ".".join(labels[-2:])
            depth = max(0, len(labels) - 2)
        ip = 0
    digits = sum(ch in "0123456789" for ch in url)
    features = (len(url), len(host), len(parts.path), len(parts.query), depth,
                digits, digits / len(url), url.count("-"), url.count("."),
                url.count("@"), ip)
    return features, group, depth, parts.scheme == "https" and parts.path in ("", "/")