#!/usr/bin/env python3
import functools
import json
import shutil
import re
from pathlib import Path

ROOT = Path(__file__).parent
TEMPLATE = ROOT / "template.html"
CONTENT_DIR = ROOT / "content"
SCREENS_DIR = ROOT / "screens"
PREVIEW_DIR = SCREENS_DIR / "preview"
SCREEN_RE = re.compile(r"<!-- screen -->\n(.*?)\n<!-- /screen -->", re.S)

LANGUAGES = {
    "en": {"out": "index.html", "url": "https://vbrazhnik.github.io/obleek/", "og_locale": "en_US", "asset_base": ""},
    "bg": {"out": "bg/index.html", "url": "https://vbrazhnik.github.io/obleek/bg/", "og_locale": "bg_BG", "asset_base": "../"},
    "cs": {"out": "cs/index.html", "url": "https://vbrazhnik.github.io/obleek/cs/", "og_locale": "cs_CZ", "asset_base": "../"},
    "de": {"out": "de/index.html", "url": "https://vbrazhnik.github.io/obleek/de/", "og_locale": "de_DE", "asset_base": "../"},
    "es": {"out": "es/index.html", "url": "https://vbrazhnik.github.io/obleek/es/", "og_locale": "es_ES", "asset_base": "../"},
    "fr": {"out": "fr/index.html", "url": "https://vbrazhnik.github.io/obleek/fr/", "og_locale": "fr_FR", "asset_base": "../"},
    "id": {"out": "id/index.html", "url": "https://vbrazhnik.github.io/obleek/id/", "og_locale": "id_ID", "asset_base": "../"},
    "it": {"out": "it/index.html", "url": "https://vbrazhnik.github.io/obleek/it/", "og_locale": "it_IT", "asset_base": "../"},
    "kk": {"out": "kk/index.html", "url": "https://vbrazhnik.github.io/obleek/kk/", "og_locale": "kk_KZ", "asset_base": "../"},
    "nl": {"out": "nl/index.html", "url": "https://vbrazhnik.github.io/obleek/nl/", "og_locale": "nl_NL", "asset_base": "../"},
    "pl": {"out": "pl/index.html", "url": "https://vbrazhnik.github.io/obleek/pl/", "og_locale": "pl_PL", "asset_base": "../"},
    "pt": {"out": "pt/index.html", "url": "https://vbrazhnik.github.io/obleek/pt/", "og_locale": "pt_PT", "asset_base": "../"},
    "ro": {"out": "ro/index.html", "url": "https://vbrazhnik.github.io/obleek/ro/", "og_locale": "ro_RO", "asset_base": "../"},
    "sk": {"out": "sk/index.html", "url": "https://vbrazhnik.github.io/obleek/sk/", "og_locale": "sk_SK", "asset_base": "../"},
    "sr": {"out": "sr/index.html", "url": "https://vbrazhnik.github.io/obleek/sr/", "og_locale": "sr_RS", "asset_base": "../"},
    "tr": {"out": "tr/index.html", "url": "https://vbrazhnik.github.io/obleek/tr/", "og_locale": "tr_TR", "asset_base": "../"},
    "uk": {"out": "uk/index.html", "url": "https://vbrazhnik.github.io/obleek/uk/", "og_locale": "uk_UA", "asset_base": "../"},
}

AUTONYMS = {
    "en": "English",
    "uk": "Українська",
    "bg": "Български",
    "cs": "Čeština",
    "de": "Deutsch",
    "es": "Español",
    "fr": "Français",
    "it": "Italiano",
    "kk": "Қазақ тілі",
    "nl": "Nederlands",
    "pl": "Polski",
    "pt": "Português",
    "ro": "Română",
    "sk": "Slovenčina",
    "sr": "Српски",
    "tr": "Türkçe",
    "id": "Bahasa Indonesia",
}


def hreflang_block():
    lines = []
    for lang, cfg in LANGUAGES.items():
        lines.append(f'<link rel="alternate" hreflang="{lang}" href="{cfg["url"]}" />')
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{LANGUAGES["en"]["url"]}" />')
    return "\n".join(lines)


def lang_switch_block(current_lang, current_cfg):
    lines = []
    for lang, name in AUTONYMS.items():
        href = current_cfg["asset_base"] + (f"{lang}/" if lang != "en" else "") or "./"
        current = ' aria-current="true"' if lang == current_lang else ""
        lines.append(f'          <li><a href="{href}"{current}>{name}</a></li>')
    return "\n".join(lines)


@functools.cache
def screen_fragment(name):
    path = SCREENS_DIR / f"{name}.html"
    match = SCREEN_RE.search(path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{path.relative_to(ROOT)} has no <!-- screen --> ... <!-- /screen --> block")
    return match.group(1)


def include_screens(html):
    def sub(match):
        indent, name = match.group(1), match.group(2)
        return "\n".join(indent + line if line else line for line in screen_fragment(name).split("\n"))

    return re.sub(r"^([ \t]*)\{\{screen:([\w-]+)\}\}", sub, html, flags=re.M)


# Percent signs as the app's NumberFormat.getPercentInstance places them (CLDR patterns).
PERCENT_FORMAT = {
    "en": "{}%", "bg": "{}%", "cs": "{}\u00a0%", "de": "{}\u00a0%", "es": "{}\u00a0%", "fr": "{}\u202f%", "id": "{}%",
    "it": "{}%", "kk": "{}%", "nl": "{}%", "pl": "{}%", "pt": "{}%", "ro": "{}\u00a0%", "sk": "{}\u00a0%", "sr": "{}%",
    "tr": "%{}", "uk": "{}%",
}


def fill(html, strings, source, lang):
    """{{key}} is a string; {{pct:22}} a percent; {{key:22}} a string whose %1$s is that percent;
    {{initial:key}} the string's first letter, upper-cased, as on the app's person tiles."""
    def sub(match):
        key, arg = match.group(1), match.group(2)
        if key == "initial":
            if arg not in strings:
                raise KeyError(f"missing key '{arg}' used in {source}")
            return strings[arg].strip()[0].upper()
        if key == "screen":
            raise ValueError(f"{{{{screen:{arg}}}}} must stand alone on its line in {source}")
        if key == "pct":
            return PERCENT_FORMAT[lang].format(arg)
        if key not in strings:
            raise KeyError(f"missing key '{key}' used in {source}")
        value = strings[key]
        if arg is None:
            return value
        if "%1$s" not in value:
            raise ValueError(f"'{key}' has no %1$s for {{{{{key}:{arg}}}}} in {source}")
        return value.replace("%1$s", PERCENT_FORMAT[lang].format(arg))

    html = re.sub(r"\{\{(\w+)(?::(\w+))?\}\}", sub, html)
    left = re.search(r"\{\{[^}]*\}\}", html)
    if left:
        raise ValueError(f"unfilled placeholder {left.group(0)} in {source}")
    return html


def build_previews(lang, strings):
    """Writes screens/preview/<lang>/<screen>.html, each screen filled with the language's strings."""
    out_dir = PREVIEW_DIR / lang
    out_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(SCREENS_DIR.glob("*.html")):
        html = path.read_text(encoding="utf-8")
        html = html.replace('<html lang="en">', f'<html lang="{lang}">')
        html = html.replace('"../assets/', '"../../../assets/')
        html = fill(html, strings, f"screens/{path.name} ({lang}.json)", lang)
        (out_dir / path.name).write_text(html, encoding="utf-8")


def build(lang, cfg):
    strings = json.loads((CONTENT_DIR / f"{lang}.json").read_text(encoding="utf-8"))
    strings.setdefault("canonical_url", cfg["url"])
    strings.setdefault("og_locale", cfg["og_locale"])
    strings.setdefault("asset_base", cfg["asset_base"])
    strings.setdefault("lang_code_upper", lang.upper())
    play_hl = cfg["og_locale"].replace("_", "-")
    strings.setdefault("google_play_url", f"https://play.google.com/store/apps/details?id=com.vbrazhnik.obleek&amp;hl={play_hl}")

    html = include_screens(TEMPLATE.read_text(encoding="utf-8"))
    html = html.replace("{{hreflang_links}}", hreflang_block())
    html = html.replace("{{lang_switch_links}}", lang_switch_block(lang, cfg))

    html = fill(html, strings, f"template.html ({lang}.json)", lang)

    out_path = ROOT / cfg["out"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"wrote {out_path.relative_to(ROOT)}")
    build_previews(lang, strings)


def write_sitemap():
    alternates = "\n".join(
        f'    <xhtml:link rel="alternate" hreflang="{lang}" href="{cfg["url"]}" />' for lang, cfg in LANGUAGES.items()
    ) + f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{LANGUAGES["en"]["url"]}" />'
    urls = "\n".join(
        f"  <url>\n    <loc>{cfg['url']}</loc>\n    <changefreq>monthly</changefreq>\n    <priority>1.0</priority>\n{alternates}\n  </url>"
        for cfg in LANGUAGES.values()
    )
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        f"{urls}\n</urlset>\n",
        encoding="utf-8",
    )
    print("wrote sitemap.xml")


if __name__ == "__main__":
    shutil.rmtree(PREVIEW_DIR, ignore_errors=True)
    for lang, cfg in LANGUAGES.items():
        build(lang, cfg)
    write_sitemap()
