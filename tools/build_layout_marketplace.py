#!/usr/bin/env python3
"""
build_layout_marketplace.py - maintain the PUBLIC cdgc-layouts repository.

WARNING: CDGC layouts are handled ONLY through Informatica internal APIs; no MCP or
public API exists for CDGC layouts. This tool itself is offline (reads/writes files).

  ingest BUNDLE --repo DIR [--persona P --use-case U --industry A,B --audience TEXT
         --description TEXT --kind-note TEXT --release R --slug S]
        Sanitise one cdgc-layout-export/1 bundle (layout_builder.py export / hand-built),
        write layouts/<asset_type_slug>/<slug>.layout.json and record its catalog metadata
        in tools/layout_meta.json.
  build --repo DIR
        Regenerate catalog.json, README.md (gallery) and SCHEMA.md from layouts/ + metadata.
        Screenshots are detected by file name: <slug>.page.png / <slug>.editor.png.
  scan  --repo DIR
        Fail (exit 1) when a layout file still contains an e-mail, URL, pod host, UUID or tenant ca_ id.

Slug rule: re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60]
"""
import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXPORT_FORMAT = "cdgc-layout-export/1"
CATALOG_FORMAT = "cdgc-layout-catalog/1"
RAW_BASE = "https://raw.githubusercontent.com/fboulbellout/cdgc-layouts/main"
WARNING = ("These layouts are created and imported ONLY through Informatica internal APIs; no MCP or "
           "public API exists for CDGC layouts. Internal APIs can change between releases.")

PATTERNS = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "url": re.compile(r"https?://[^\s\"']+"),
    "pod host": re.compile(r"[\w.-]+\.(?:informaticacloud|infacloud|informatica|infaqa)\w*\.com", re.I),
    "uuid": re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"),
    "tenant attribute id": re.compile(r"\bca_\d{6,}\b"),
}


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:60]


def type_label(cls):
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    try:
        import layout_builder as lb
        if cls in lb.TYPE_REGISTRY:
            return lb.TYPE_REGISTRY[cls][0]
    except Exception:
        pass
    return cls.rsplit(".", 1)[-1]


def sanitise(bundle):
    """Drop everything that identifies the source environment. Returns (bundle, findings)."""
    b = json.loads(json.dumps(bundle))
    if b.get("format") != EXPORT_FORMAT:
        raise ValueError("not a cdgc-layout-export/1 bundle")
    b["source"] = {}
    b["exportedAt"] = (b.get("exportedAt") or "")[:10]   # date only
    aud = b["layout"].get("audience") or {}
    if aud.get("roles") or aud.get("groups"):
        # role / group names are tenant specific: keep the names (portable) but never ids
        pass
    return b, find_sensitive(b)


def find_sensitive(obj):
    blob = json.dumps(obj, ensure_ascii=False)
    out = []
    for k, rx in PATTERNS.items():
        for m in sorted(set(rx.findall(blob))):
            out.append((k, m))
    return out


def _load(p, default=None):
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default


def _dump(p, data):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def cmd_ingest(a):
    with open(a.bundle, encoding="utf-8") as f:
        raw = json.load(f)
    b, bad = sanitise(raw)
    if bad:
        sys.exit("refusing to ingest, sensitive values remain: " + "; ".join(f"{k}={v}" for k, v in bad[:5]))
    lay = b["layout"]
    slug = a.slug or slugify(lay["name"])
    tslug = slugify(type_label(lay["assetType"]))
    rel = f"layouts/{tslug}/{slug}.layout.json"
    _dump(os.path.join(a.repo, rel), b)
    metap = os.path.join(a.repo, "tools", "layout_meta.json")
    meta = _load(metap, {})
    meta[slug] = {k: v for k, v in {
        "persona": a.persona, "use_case": a.use_case,
        "industry": [x.strip() for x in (a.industry or "").split(",") if x.strip()],
        "audience": a.audience, "description": a.description or lay.get("description") or "",
        "exported_from_release": a.release, "path": rel,
    }.items() if v not in (None, "")}
    _dump(metap, meta)
    print(f"ingested '{lay['name']}' -> {rel}")


def _kind_label(k):
    return {"page": "Asset page", "create": "Create page", "preview": "Preview card"}.get(k, k)


def build_catalog(repo):
    meta = _load(os.path.join(repo, "tools", "layout_meta.json"), {})
    items = []
    root = os.path.join(repo, "layouts")
    for tdir in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        for fn in sorted(os.listdir(os.path.join(root, tdir))):
            if not fn.endswith(".layout.json"):
                continue
            slug = fn[: -len(".layout.json")]
            rel = f"layouts/{tdir}/{fn}"
            with open(os.path.join(root, tdir, fn), encoding="utf-8") as f:
                b = json.load(f)
            lay = b["layout"]
            m = meta.get(slug, {})
            def shot(suffix):
                p = f"layouts/{tdir}/{slug}.{suffix}.png"
                return p if os.path.exists(os.path.join(repo, p)) else None
            items.append({
                "name": lay["name"], "slug": slug, "path": rel,
                "preview_page": shot("page"), "preview_editor": shot("editor"),
                "asset_type": lay["assetType"], "asset_type_label": type_label(lay["assetType"]),
                "kind": lay.get("kind", "page"),
                "persona": m.get("persona") or (lay.get("persona") or {}).get("name") or "",
                "industry": m.get("industry") or [],
                "use_case": m.get("use_case") or "",
                "custom_attributes": [x["name"] for x in b.get("attributes", [])],
                "attribute_count": len(b.get("attributes", [])),
                "audience": m.get("audience") or ("Everyone" if (lay.get("audience") or {}).get("all") else "Selected roles/groups"),
                "exported_from_release": m.get("exported_from_release") or "",
                "description": m.get("description") or lay.get("description") or "",
            })
    items.sort(key=lambda i: (i["asset_type_label"], i["kind"], i["name"]))
    return {"format": CATALOG_FORMAT, "count": len(items), "warning": WARNING, "layouts": items}


def render_readme(cat):
    L = []
    L.append("# CDGC Layout Library\n")
    L.append("Ready-made, shareable page layouts for Informatica Cloud Data Governance and Catalog (CDGC): "
             "asset pages, create pages and the custom attributes they need, each with a screenshot where one is available.\n")
    L.append(f"> **PUBLIC repository.** Do not add customer, user or tenant data.\n>\n> **Warning:** {WARNING}\n")
    L.append(f"**{cat['count']} layouts**\n")
    L.append("## Use it with Claude Code\n")
    L.append("Install the `cdgc-layout-toolkit` plugin (skills `cdgc-layout-nlp` and `cdgc-layout-migrate`), then:\n")
    L.append("```bash\n"
             "# browse\n"
             "python3 layout_builder.py marketplace list [--asset-type \"AI Use Case\"] [--persona steward] [--search term]\n"
             "# download a layout (add --with-screenshots for the pictures)\n"
             "python3 layout_builder.py marketplace pull \"AI Use Case Intake\" --out ./layouts_pulled\n"
             "# check it against your environment (dry run, creates nothing)\n"
             "python3 layout_builder.py marketplace import \"AI Use Case Intake\"\n"
             "# really import: attributes first, layout lands as Draft\n"
             "python3 layout_builder.py marketplace import \"AI Use Case Intake\" --apply --create-missing\n"
             "```\n")
    L.append("Or just ask Claude: *\"show me the layout library\"*, *\"get me the steward layout for glossary terms\"*.\n")
    L.append("Layouts import as **Draft**; you review and publish them in CDGC yourself.\n")
    types = []
    for it in cat["layouts"]:
        if it["asset_type_label"] not in types:
            types.append(it["asset_type_label"])
    L.append("## Gallery\n")
    for t in types:
        L.append(f"### {t}\n")
        L.append("| Layout | Type | Persona | Custom attributes | Preview |")
        L.append("|---|---|---|---|---|")
        for it in [i for i in cat["layouts"] if i["asset_type_label"] == t]:
            prev = []
            if it["preview_page"]:
                prev.append(f"[page]({it['preview_page']})")
            if it["preview_editor"]:
                prev.append(f"[editor]({it['preview_editor']})")
            L.append(f"| **{it['name']}**<br>{it['description']} | {_kind_label(it['kind'])} | {it['persona'] or '-'} | "
                     f"{it['attribute_count']} | {' / '.join(prev) or 'n/a'} |")
        L.append("")
        for it in [i for i in cat["layouts"] if i["asset_type_label"] == t]:
            pics = [p for p in (it["preview_page"], it["preview_editor"]) if p]
            if pics:
                L.append(f"**{it['name']}**\n")
                L.append(" ".join(f'<img src="{p}" width="48%" alt="{it["name"]}">' for p in pics) + "\n")
    L.append("## Contribute\n")
    L.append("Export your layout (`layout_builder.py export <uuid> --out bundle.json`), then "
             "`python3 tools/build_layout_marketplace.py ingest bundle.json --repo . --persona ... --use-case ...` "
             "and `build --repo .`. The tool refuses bundles that contain e-mails, URLs, pod hosts or tenant ids. "
             "See SCHEMA.md.\n")
    return "\n".join(L)


SCHEMA = """# Formats

## Layout bundle - `cdgc-layout-export/1` (`layouts/<asset_type_slug>/<slug>.layout.json`)
```
{ "format": "cdgc-layout-export/1",
  "exportedAt": "YYYY-MM-DD",
  "source": {},                      // intentionally empty in this library
  "layout": { name, description, kind: page|create|preview, assetType (class name), order,
              audience: {all:true} | {roles:[names]} | {groups:[names]},
              persona?: {name, goal}, tabs:[...] },       // attributes referenced by NAME, not id
  "attributes": [ { name, datatype, constraint (LIST_OF_VALUES enums...), multivalued, mandatory,
                    searchable, assetTypes:[{className, conditions}], placeholderText, description } ],
  "warnings": [] }
```
Native attributes keep their portable standard ids (`core.name`, `com.infa.ccgf...`). Custom attributes are
referenced by name and fully defined in `attributes`, so an importer can create the missing ones.

## Catalog - `cdgc-layout-catalog/1` (`catalog.json`)
`{format, count, warning, layouts:[{name, slug, path, preview_page, preview_editor, asset_type, asset_type_label,
kind, persona, industry[], use_case, custom_attributes[], attribute_count, audience, exported_from_release, description}]}`

Screenshots: `<slug>.page.png` (real asset or create page) and `<slug>.editor.png` (layout editor), next to the bundle.
Slug rule: `re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60]`.

## Sanitising rules
No user names, e-mails, org/tenant ids, pod hosts, deep links or source attribute ids. `tools/build_layout_marketplace.py scan`
enforces this. Screenshots are reviewed by hand before publishing.

## Warning
""" + WARNING + "\n"


def cmd_build(a):
    cat = build_catalog(a.repo)
    _dump(os.path.join(a.repo, "catalog.json"), cat)
    with open(os.path.join(a.repo, "README.md"), "w", encoding="utf-8") as f:
        f.write(render_readme(cat))
    with open(os.path.join(a.repo, "SCHEMA.md"), "w", encoding="utf-8") as f:
        f.write(SCHEMA)
    print(f"catalog.json ({cat['count']} layouts), README.md, SCHEMA.md written")


def cmd_scan(a):
    bad = 0
    for dp, _, fns in os.walk(os.path.join(a.repo, "layouts")):
        for fn in fns:
            if fn.endswith(".json"):
                with open(os.path.join(dp, fn), encoding="utf-8") as f:
                    for k, v in find_sensitive(json.load(f)):
                        print(f"{fn}: {k}: {v}")
                        bad += 1
    print("clean" if not bad else f"{bad} finding(s)")
    sys.exit(1 if bad else 0)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    i = s.add_parser("ingest")
    i.add_argument("bundle")
    i.add_argument("--repo", required=True)
    for k in ("persona", "use-case", "industry", "audience", "description", "release", "slug"):
        i.add_argument("--" + k)
    i.set_defaults(func=cmd_ingest)
    b = s.add_parser("build")
    b.add_argument("--repo", required=True)
    b.set_defaults(func=cmd_build)
    c = s.add_parser("scan")
    c.add_argument("--repo", required=True)
    c.set_defaults(func=cmd_scan)
    a = p.parse_args(argv)
    if hasattr(a, "use_case") is False:
        pass
    a.func(a)


if __name__ == "__main__":
    main()
