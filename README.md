# station-token-role-separator

A shell-only guard that keeps two kinds of relay-station credentials from
being mixed up: a station system-access token (for daily check-in and account
reads) versus an inference API key (for model calls). It validates a planned
set of calls against credential *metadata* before anything is sent.

This repository is a shell: pure functions, a CLI shape, and design notes.
It never accepts, stores, or prints a raw secret value, and it makes no
network calls.

## Where the idea comes from

From operating several relay stations where each station issues two different
credentials that look interchangeable but are not: a system-access token used
by the station's web user endpoints (check-in, balance/account reads) and a
separate `sk-`-prefixed key used by its OpenAI-compatible inference API.
Keeping both in one undifferentiated pile invites two failure shapes: calling
inference with the check-in token (auth errors that look like an outage) and
calling check-in with the inference key (silent no-op or wrong-account reads).
The fix that worked was naming the role of every credential, storing the two
roles in separate connectors, and checking role-versus-action before a call.
This shell distils that check; no real station, account, or credential is
included.

## Design notes

- Credentials are described by metadata only: `name`, `role`
  (`station_system`, `inference_key`, or `unknown`), and `shape`
  (`sk_prefixed`, `opaque`, or `unknown`). Raw values never enter the tool.
- `station_system` may perform `checkin` and `account_read` only.
  `inference_key` may perform `inference` only.
- An unknown role, an unknown action, a missing credential, or a
  role/action mismatch blocks the plan (`verdict: blocked`).
- A shape that does not match the role's expected shape only warns
  (`verdict: warn`): shapes are a hint that a credential was filed under the
  wrong role, not proof.
- Pure functions in `src/core.py`; IO lives only in `src/cli.py`.

## Usage

Create an input file (example values only):

```json
{
  "credentials": [
    {"name": "station-a-checkin", "role": "station_system", "shape": "opaque"},
    {"name": "station-a-inference", "role": "inference_key", "shape": "sk_prefixed"}
  ],
  "planned_calls": [
    {"credential": "station-a-checkin", "action": "checkin"},
    {"credential": "station-a-inference", "action": "inference"}
  ]
}
```

Run:

```bash
python3 -m src.cli input.json
```

Exit codes: `0` ok, `1` warn (shape mismatch only), `2` blocked.
The verdict JSON lists every issue with credential, action, kind, and detail,
plus a summary count block.

## Tests

```bash
python3 -m unittest discover -s test
```

Tests cover both roles' allowed actions, mismatch blocking, unknown
role/action/credential, shape warnings, empty plans, and CLI exit codes.

## License

MIT. See `LICENSE`.
