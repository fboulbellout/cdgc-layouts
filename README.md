# CDGC Layout Library

Ready-made, shareable page layouts for Informatica Cloud Data Governance and Catalog (CDGC): asset pages, create pages and the custom attributes they need, each with a screenshot where one is available.

> **PUBLIC repository.** Do not add customer, user or tenant data.
>
> **Warning:** These layouts are created and imported ONLY through Informatica internal APIs; no MCP or public API exists for CDGC layouts. Internal APIs can change between releases.

**5 layouts**

## Use it with Claude Code

Install the `cdgc-layout-toolkit` plugin (skills `cdgc-layout-nlp` and `cdgc-layout-migrate`), then:

```bash
# browse
python3 layout_builder.py marketplace list [--asset-type "AI Use Case"] [--persona steward] [--search term]
# download a layout (add --with-screenshots for the pictures)
python3 layout_builder.py marketplace pull "AI Use Case Intake" --out ./layouts_pulled
# check it against your environment (dry run, creates nothing)
python3 layout_builder.py marketplace import "AI Use Case Intake"
# really import: attributes first, layout lands as Draft
python3 layout_builder.py marketplace import "AI Use Case Intake" --apply --create-missing
```

Or just ask Claude: *"show me the layout library"*, *"get me the steward layout for glossary terms"*.

Layouts import as **Draft**; you review and publish them in CDGC yourself.

## Gallery

### BusinessTerm

| Layout | Type | Persona | Custom attributes | Preview |
|---|---|---|---|---|
| **Business Term - Business User**<br>Plain-language glossary term page: definition, examples, format, who owns it and related assets. | Asset page | Business User | 0 | n/a |
| **Business Term - Data Steward**<br>Stewardship view of a glossary term: quality, ownership detail, relationships, hierarchy, history and open tasks. | Asset page | Data Steward | 0 | n/a |

### Policy

| Layout | Type | Persona | Custom attributes | Preview |
|---|---|---|---|---|
| **Policy - Compliance Officer**<br>Compliance view of a policy: type, effective period, review dates, owners and related assets. | Asset page | Compliance Officer | 0 | n/a |

### UseCase

| Layout | Type | Persona | Custom attributes | Preview |
|---|---|---|---|---|
| **AI Use Case Intake**<br>Guided create form for a new AI Use Case: overview, intake questionnaire and stakeholders in one page. | Create page | Use case requester | 7 | [editor](layouts/ai-use-case/ai-use-case-intake.editor.png) |
| **AI Use Case - Business Users**<br>Business-friendly AI Use Case page: overview, intake answers, risk tiers and regulatory flags, with owners and related assets. | Asset page | Business User | 68 | [page](layouts/ai-use-case/ai-use-case-business-users.page.png) / [editor](layouts/ai-use-case/ai-use-case-business-users.editor.png) |

**AI Use Case Intake**

<img src="layouts/ai-use-case/ai-use-case-intake.editor.png" width="48%" alt="AI Use Case Intake">

**AI Use Case - Business Users**

<img src="layouts/ai-use-case/ai-use-case-business-users.page.png" width="48%" alt="AI Use Case - Business Users"> <img src="layouts/ai-use-case/ai-use-case-business-users.editor.png" width="48%" alt="AI Use Case - Business Users">

## Contribute

Export your layout (`layout_builder.py export <uuid> --out bundle.json`), then `python3 tools/build_layout_marketplace.py ingest bundle.json --repo . --persona ... --use-case ...` and `build --repo .`. The tool refuses bundles that contain e-mails, URLs, pod hosts or tenant ids. See SCHEMA.md.
