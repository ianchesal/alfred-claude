# Claude for Alfred

An Alfred 5 workflow that opens a new Claude.app chat with text typed in the Alfred bar
prefilled into the composer.

## Commands

```bash
make test            # 29 tests, /usr/bin/python3 -m unittest
make build           # zips src/ contents -> dist/alfred-claude.alfredworkflow
make open-in-alfred  # builds, then hands the bundle to Alfred (shows an import sheet you must click)
make clean           # rm -rf dist
```

`make build` depends on `test`, so a failing suite cannot be packaged.

## Layout

| Path | Role |
|---|---|
| `src/bin/new_chat.py` | All logic. `build_url()` is pure; `main()` launches and reports. |
| `src/info.plist` | Alfred workflow definition. Generated via `plistlib`, committed as readable XML. |
| `src/icon.png` | Workflow icon, 256×256, from Claude.app's `electron.icns`. |
| `tests/test_new_chat.py` | Unit tests for `build_url` and `main`. |
| `tests/test_info_plist.py` | Structural assertions on the plist wiring. |

The workflow chain is **Keyword → Run Script → Post Notification**.

## Non-obvious constraints

Each of these looks like it could be simplified. None of them can.

**`/usr/bin/python3`, always spelled absolutely.** Alfred runs scripts with a minimal `PATH`, so
bare `python3` or `python` will not resolve. Same reason `open` is spelled `/usr/bin/open`. Note
that `/usr/bin/python3` is an xcode-select *stub* — it needs Apple's Command Line Tools behind it.

**Truncation counts UTF-16 code units, not code points.** `LIMIT_UTF16_UNITS = 14336` mirrors
Claude.app's own `t.slice(0, 14336)` on a JavaScript string. Python's `len()` counts code points, so
`text[:14336]` is *wrong*: 14,336 emoji is 14,336 code points but 28,672 UTF-16 units, meaning a
code-point limit passes the message through untouched and Claude.app then silently discards half of
it. `errors="ignore"` on the decode drops a partial surrogate rather than emitting the lone
surrogate Claude.app would — deliberate, and safer, since a lone surrogate makes `quote()` raise.

**`quote(text, safe="")` — the empty safe-set is load-bearing.** `quote`'s default safe-set includes
`/`, and it leaves `+` alone, which Claude.app would then decode as a space.

**Encode exactly once.** Claude.app decodes `q` and re-encodes it into the `https://claude.ai/new`
URL itself. Encoding twice delivers literal `%20` into the composer.

**`main()` must print nothing on success.** The Post Notification object is gated on
`onlyshowifquerypopulated`, so any stray stdout on the success path becomes a spurious notification
on every single new chat.

**Four plist values fail silently at runtime if changed.** All were derived by inspecting real
installed workflows, not guessed — `tests/test_info_plist.py` asserts every one:

| Key | Value | Why |
|---|---|---|
| `argumenttype` | `1` | argument optional, so bare `claude` opens an empty chat |
| `type` (script) | `0` | `/bin/bash`. `8` is external-script mode, which would depend on the executable bit surviving git → zip → Alfred import |
| `scriptargtype` | `1` | pass input as argv, populating `"$1"`. With `0` Alfred substitutes `{query}` and `"$1"` arrives **empty** — every chat opens blank |
| `onlyshowifquerypopulated` | `true` | without it, every successful chat raises an empty notification |

**The plist script body wraps Python in bash on purpose.** If Python never starts (missing Command
Line Tools), it exits non-zero with empty stdout — which the notification gating would suppress,
making the keyword do nothing with no message. The wrapper substitutes a fallback so that failure is
never invisible. It forwards Python's own message when there is one.

## Deliberately not features

Do not add these back without a reason that has changed:

- **Auto-send.** `?q=` prefills and waits; this is intended. Sending would need a synthesized
  keystroke via System Events, hence Accessibility permission.
- **Listing recent chats.** No local source exists: the app's IndexedDB and Local Storage hold no
  conversation records. The only source is a private claude.ai endpoint behind a Keychain-sealed
  session cookie.
- **`surface=cowork` / `composer=mini`.** Recognized by the deep-link router but out of scope.
- **Type annotations, CI, linters.** Three functions, stdlib only. YAGNI.
- **A `make install` target.** `open` on a `.alfredworkflow` shows an import sheet the user must
  click. `open-in-alfred` is named to avoid implying an unattended install.

## Testing notes

Tests run on system Python with no pip, no venv, and no network. `build_url` being pure is what makes
the encoding contract testable without spawning anything; `main`'s launch is verified with
`subprocess.call` patched.

Unit tests can only prove this project's encoder emits what was intended — they cannot prove
Claude.app *decodes* it the same way. That half of the contract was verified by hand against
**Claude.app 1.25927.0**: `&`/`?`, `#`, a literal `+`, emoji/accents/CJK, a multi-line message, and a
14,336-emoji at-limit message all round-tripped correctly. If you change the encoding, that manual
pass has to be redone.

## The fragile dependency

The `claude://claude.ai/new?q=…` route is **not a documented or supported API.** It was determined by
extracting `app.asar` from Claude.app and reading its deep-link router. A Claude.app update could
change or remove it, and the failure would be **silent**: the app still comes to the front, the
composer is just empty. Nothing in the code can detect this. The README records the verified version
for exactly this reason — if prefill stops working, that version is the first thing to check.
