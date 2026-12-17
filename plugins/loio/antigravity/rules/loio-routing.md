---
trigger: model_decision
description: "Route Loio, e-signature and contract-signing requests to the Loio skills and the Loio connector's tools"
---

# Loio routing

When a request involves Loio, e-signatures, sending a document to be signed, signing status, a signed copy, or Loio documents and templates:

1. Load the `loio-core` skill first, then the skill it names for the task: `loio-create-document`, `loio-edit-document`, `loio-pdf-fields`, `loio-send-for-signature`, `loio-track-signatures` or `loio-templates`.
2. Do the work with the Loio connector's tools. If they are not available, say so and explain how to connect Loio; do not simulate a result.

Never say a document was created, sent, revoked or signed without the tool result that shows it. Sending, reminding, revoking and declining email other people: confirm once with the user unless their message already asked for exactly that.
