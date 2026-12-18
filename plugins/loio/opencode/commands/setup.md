---
description: Connect Loio and check that it works
---

# Loio setup

Check that the Loio connector is connected and working. Change nothing in the user's Loio account: no uploads, no edits, nothing sent.

1. Look for the Loio tools in your tool list (search for them if tools are deferred), for example `get_account` with a client prefix.

2. **If there is no Loio tool**, load the `loio-core` skill, read its `references/connecting.md`, and tell the user how to connect Loio in this client. Stop there. Do not change the client's MCP settings yourself and do not ask for a password, token or code.

3. **If the tools are there**, call `get_account`, then `get_usage_limits`, and report in a few lines:
   - the account's name and plan, and its workspaces (personal or team, and the user's role in each);
   - signature requests and template uses left this period, and when they reset (a limit of -1 is unlimited);
   - how uploads will work here: by curl when you have a shell that can reach `api.loio.com`, otherwise through a browser link the user opens.

4. Finish with three things the user can ask for, for example: "Draft an NDA for Acme and send it", "Who still has to sign?", "Add signature fields to my PDF".

If `get_account` fails with a sign-in error, say that Loio needs to be reconnected in the client's connector settings.
