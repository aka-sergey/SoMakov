# Local evidence and asset cards

Pass one JSON object or a list. A synthetic example follows. The two files are local inputs relative to the JSON file. Use actual object revisions, license evidence, units and sources in real work.

```json
[
  {"id":"demo.r1.height","kind":"fact","object":"demo","revision":"r1","source":"project drawing","locator":"sheet 2, dimension H","rights":"private project","status":"verified","summary":"Seat height","data":{"value":460,"unit":"mm"},"file":"drawing.pdf"},
  {"id":"demo.r1.seat","kind":"asset","object":"demo","revision":"r1","source":"local rebuild","locator":"mesh Seat","rights":"private project","status":"illustrative","summary":"Seat proxy","file":"seat.glb","depends":["demo.r1.height"]}
]
```

    python3 scripts/vault.py project.db put cards.json
    python3 scripts/vault.py project.db find seat --kind asset --status illustrative --limit 2
    python3 scripts/vault.py project.db get demo.r1.seat --paths
    python3 scripts/vault.py project.db check

- Required nonempty strings are id, kind (fact or asset), object, revision, source, locator, rights, status (verified, calculated, illustrative, unknown) and summary. For a public URL strip secrets. Keep locators precise, e.g. page, joint, Git commit or figure. Use stable IDs scoped to revision. Put small structured values in data, up to 4096 JSON characters.
- Assets need file. External facts without a local snapshot need review_by (YYYY-MM-DD, last valid local day). Optional for all other records. Choose by volatility. Pin revision and retrieval date for web claims. The utility checks local bytes and dates only. No live web verification, privacy screening or license determination.
- put is an atomic upsert. Only submit new or revalidated records. depends pins other card versions, e.g. plan → asset → measurement. Reusing an ID replaces its record. Record a separate card for each relevant linked texture, file or context. Keep the DB and snapshots private. Do not copy the DB to a public page.
- find matches all case-folded substrings, with exact optional filters. Use an empty quoted query to list up to limit matches (default 3, max 20). get and find hide paths unless --paths. Local sources are SHA-256 checked once per invocation as needed. Changed or unavailable data and expired dependencies are suppressed. Run check [ID] for a full or targeted audit. A stale check or missing get returns 1, invalid input returns 2.
- Refresh the changed source first. Recompute only affected dependents, then put the reviewed derived cards. Never simply re-submit a stale project manifest. A valid hash proves byte identity, not factual accuracy.
