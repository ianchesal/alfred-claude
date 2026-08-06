# Claude for Alfred

Start a new [Claude.app](https://claude.ai/download) chat from the Alfred bar.

Type `claude` followed by your message. Claude.app comes to the front with a new
chat and your message already in the composer.

    claude explain UTF-16 surrogate pairs

The message is **not sent automatically.** Review it and press Enter in Claude.app.
Type `claude` on its own to open an empty new chat.

## Requirements

- macOS with [Alfred 5](https://www.alfredapp.com/) and the Powerpack
- Claude.app installed
- No third-party dependencies and no network requests
- `/usr/bin/python3` requires Apple's Command Line Tools. Install them with
  `xcode-select --install` if you haven't already — without them,
  `/usr/bin/python3` is a stub that fails to run, and the workflow will
  appear to do nothing

## Install

Download the latest `alfred-claude.alfredworkflow` from
[Releases](https://github.com/ianchesal/alfred-claude/releases) and double-click it.

To build from source: `make build`, then `make open-in-alfred`.

## Notes and limitations

**Message length.** Claude.app truncates the incoming message at 14,336 UTF-16
code units and gives no warning. This workflow truncates at the same point so the
behavior is predictable. Note that emoji and other non-BMP characters count as
two units each.

**Changing the keyword.** `claude` is the default. To change it, open Alfred
Preferences → Workflows → Claude and edit the Keyword object.

**How it works, and how it might break.** The workflow opens a
`claude://claude.ai/new?q=…` deep link. That URL scheme is not a documented,
supported API — it was determined by inspecting Claude.app and verified against
**version 1.25927.0**. A future Claude.app update could change or remove the route.
If that happens the failure is silent: Claude.app will still come to the front, but
with an empty composer. Please
[file an issue](https://github.com/ianchesal/alfred-claude/issues) if prefill stops
working.

## Unaffiliated

This project is not affiliated with, endorsed by, or sponsored by Anthropic.
"Claude" and the Claude icon are trademarks of Anthropic PBC.

## License

MIT — see [LICENSE](LICENSE).
