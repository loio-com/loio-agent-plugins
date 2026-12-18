---
description: Show what is out for signature in Loio and what waits for you
---

# Loio status

Give the user a short picture of their signature requests. Read only: do not remind, revoke or decline anything from this command.

1. Call `list_envelopes` with `statuses: ["pending"]`. If the user named a workspace, pass its id from `get_account`.

2. Report in three groups, leaving out a group that is empty, one row per envelope in the shape `list_envelopes` asks for:
   - **Waiting for you**: any envelope where the signer marked `isMe` is `pending` or `visited`. The user signs these in Loio.
   - **Waiting for others**: outgoing envelopes where someone else has not signed yet.
   - **Expiring within 7 days**: any of the above, with the date.

3. If nothing is pending, say so in one sentence, and mention the most recent finalized envelope if `list_envelopes` with `statuses: ["signed"]` shows one from the last 7 days.

4. End with one line of what you can do next: remind the signers, revoke a request, or fetch a signed copy. Do none of it until asked.
