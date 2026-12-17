# ldoc_edit recipes

Each recipe is the `ops` array of one `ldoc_edit` call. Block and field ids (`"12"`, `"5"`) are examples: take real ones from `ldoc_read`, `ldoc_outline` or `ldoc_search`. Every recipe ran against the live server on 17 December 2026.

## Replace formatted text and keep it bold

`text_replace` writes plain text, so apply the format again.

```json
[
  {"op": "text_replace",
   "selection": {"block": "4", "text": {"query": "Example Partner LLC"}},
   "value": "Helix Robotics GmbH"},
  {"op": "text_format",
   "selection": {"block": "4", "text": {"query": "Helix Robotics GmbH"}},
   "format": {"bold": true}}
]
```

## Turn typed blanks into fields

For a line such as `Signature: ____________ Date: ________` in an uploaded Word file. Select each run of underscores by a range that starts after its label, so that two runs in one block cannot be mistaken for each other. The `to` query is the whole run, copied from the block. The field replaces the selected text.

```json
[
  {"op": "signer_add", "label": "Renter", "fullName": "Priya Raman", "email": "priya@fir-avenue.example",
   "ref": {"by": "key", "key": "renter"}},
  {"op": "field_insert", "type": "signature",
   "signer": {"by": "key", "key": "renter"},
   "to": {"block": "16", "text": {
     "from": {"query": "Signature: ", "point": "after"},
     "to": {"query": "____________________________", "point": "after"}}}},
  {"op": "field_insert", "type": "date",
   "signer": {"by": "key", "key": "renter"},
   "config": {"automaticSigningDate": true},
   "to": {"block": "16", "text": {
     "from": {"query": "Date: ", "point": "after"},
     "to": {"query": "______________", "point": "after"}}}}
]
```

## Turn a leftover marker into a field

The range runs from just before `[LoioField` to just after the first `]` that follows it.

```json
[
  {"op": "field_insert", "type": "text",
   "signer": {"by": "id", "id": 1},
   "to": {"block": "31", "text": {
     "from": {"query": "[LoioField", "point": "before"},
     "to": {"query": "]", "point": "after"}}},
   "config": {"hint": "Printed name and title"}}
]
```

For a signature or initials field leave `config` out. For a date field use `"type": "date"` and a config such as `{"automaticSigningDate": true}`.

## Add a signer with a signature line

`block_add` makes an empty block; its temporary id names it for the rest of the call.

```json
[
  {"op": "signer_add", "label": "Witness", "ref": {"by": "key", "key": "witness"}},
  {"op": "block_add", "to": {"block": "57", "place": "after"}, "block": {"type": "p", "id": "@wit"}},
  {"op": "text_replace", "selection": {"block": "@wit"}, "value": "Witness signature: "},
  {"op": "field_insert", "type": "signature",
   "signer": {"by": "key", "key": "witness"},
   "to": {"block": "@wit", "cursor": "after"}}
]
```

## Set a date the user gave

`field_update` replaces the field, so send its whole config with the value.

```json
[
  {"op": "field_update", "id": "5", "type": "date",
   "signer": {"by": "id", "id": 0},
   "config": {"hint": "Effective date", "dateFormat": "MMMM DD, YYYY"},
   "value": {"input": "2027-02-01"}}
]
```

## When an op fails

The result marks each op `ok`, `fail` or `skipped`:

```json
{"ops": [
  {"status": "ok", "blocks": [{"id": "7", "type": "p", "change": "edited"}]},
  {"status": "fail", "error": "No text matches query: …"},
  {"status": "skipped"}
 ],
 "nextStep": "An op failed. Earlier ops were applied but remain unsaved. …"}
```

The first op is applied and waits unsaved: do not send it again. Send the corrected second op and the third with the same `version`. When the rest is not needed, send `"ops": []` with the same `version` to save what was applied.
