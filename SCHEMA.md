# Formats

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
These layouts are created and imported ONLY through Informatica internal APIs; no MCP or public API exists for CDGC layouts. Internal APIs can change between releases.
