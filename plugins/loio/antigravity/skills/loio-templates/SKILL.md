---
name: loio-templates
description: "Find a legal template in Loio's library and start a document from it. Use when the user asks for a template, a standard or state-specific legal form (lease, bill of sale, power of attorney, NDA), or what templates Loio has."
compatibility: Requires the Loio connector (MCP server https://api.loio.com/mcp). A questionnaire template is completed by the user in a browser.
metadata:
  version: "0.1.0"
disable-slash-command: true
---

# Loio templates

Read `loio-core` first. When the user asks for a template or a standard form, look here. When they give their own terms and want the document written now, use `loio-create-document`. When it is unclear, offer both in one line.

1. **Find.** `list_templates` with a document word (`lease`, `NDA`) as `search`. For a browse by area, pass a slug from `list_template_categories`. The tool descriptions say what to do when nothing matches.
2. **Compare.** `get_template` returns the details. When a template has state versions and the user's state is unknown, ask for it once and take that version. Offer two to four candidates, each with title, state, pages, kind and cost, and give `sampleUrl` as a link when the user wants a look.
3. **Say the kind and the cost in plain words.** Call the kinds "filled in through a questionnaire on Loio" and "a ready form"; do not show the `providerType` value. A template above the plan's tier leaves the document unpaid (Loio shows it as Premium) until the user buys it in Loio: say so before using it.
4. **Use.** Call `use_template` only after the user chose, and after `get_usage_limits` (key `templates.usages`) shows a use is left. Follow `nextStep`. A questionnaire template returns a link the user opens in the browser. The questionnaire cannot be answered through tools, so do not offer to fill it in.

The result is an ordinary document. Once the questionnaire is done or the form is ready, check its type with `get_document`, then go on with `loio-edit-document`, `loio-pdf-fields` or `loio-send-for-signature`. A document that is still a draft or unpaid cannot be read, exported or emailed through tools.
