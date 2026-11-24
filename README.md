# BroTab

![GitHub](https://img.shields.io/github/license/balta2ar/brotab)
![GitHub tag (latest by date)](https://img.shields.io/github/v/tag/balta2ar/brotab)
[![PyPI version](https://badge.fury.io/py/brotab.svg)](https://badge.fury.io/py/brotab)

Control your browser's tabs from the terminal.

BroTab was created by Yuri Bochkarev.  Version 2 brings back the work done in
the [bruvtab](https://github.com/pschmitt/bruvtab) fork by Philipp Schmitt:
Manifest V3 support, JSON output, media controls, screenshots and more.

## Features

* **Cross-browser**: Support for Firefox, Chrome, Chromium, and Brave.
* **Unified interface**: List and manage tabs from multiple browsers in a single view.
* **Scriptable**: Ideal for use with `fzf`, `rofi`, or custom shell scripts.
* **JSON support**: Global `--json` flag with pretty output and terminal colors.
* **Search & Index**: Index tab contents and search them using SQLite FTS5.
* **Rich Output**: Colorized help and tables using the `rich` library.
* **Media control**: See which tabs are playing or muted, and play, pause, mute or unmute them.
* **Flexible tab selection**: Refer to tabs by ID, by a title or URL fragment, or with `--playing` / `--muted`.
* **Browser targeting**: Restrict any command to one browser with `--firefox`, `--chrome`, `--chromium`, `--brave` or `--client`.

## Usage

```txt
Usage: brotab [-h] [--target TARGET_HOSTS] [--client CLIENT_SELECTOR] [--firefox] [--chrome]
               [--chromium] [--brave] [-j] [--debug] [--no-wrap]
               {move,movetab,list,tabs,close,activate,active,play,pause,mute,unmute,screenshot,search,query,index,new,open,navigate,update,words,text,html,dup,windows,clients,install} ...

brotab (brotab = Browser Tabs) is a command-line tool that helps you manage browser tabs. It can
help you list, close, reorder, open and activate your tabs.

Positional Arguments:
  {move,movetab,list,tabs,close,activate,active,play,pause,mute,unmute,screenshot,search,query,index,new,open,navigate,update,words,text,html,dup,windows,clients,install}
    move                Move tabs around. This command lists available tabs and runs the editor.
                        In the editor you can 1) reorder tabs -- tabs will be moved in the browser
                        2) delete tabs -- tabs will be closed 3) change window ID of the tabs --
                        tabs will be moved to specified windows
    movetab             Move a specific tab to a different window and position.
                        Usage: brotab movetab <tab_id> <window_id> <index>
                        Example: brotab movetab 456 1 0
    list (tabs)         List available tabs. The command will request all available clients
                        (browser plugins, mediators), and will display browser tabs in the
                        following format: "<prefix>.<window_id>.<tab_id><Tab>Page title<Tab>URL"
    close               Close specified tab IDs. Tab IDs should be in the following format:
                        "<prefix>.<window_id>.<tab_id>". You can use "list" command to obtain tab
                        IDs (first column). Alternatively select tabs with the same filters as
                        "query" (-url, -title, +pinned, ...); use "query" to preview the match
    activate            Activate given tab ID. Tab ID should be in the following format:
                        "<prefix>.<window_id>.<tab_id>"
    active              Display active tab for each client/window in the following format:
                        "<prefix>.<window_id>.<tab_id>"
    play                Play audio/video elements in a tab. Defaults to active tabs.
    pause               Pause audio/video elements in a tab. Defaults to the first currently
                        audible tab.
    mute                Mute a browser tab. Defaults to the first currently audible tab.
    unmute              Unmute a browser tab. Defaults to active tabs.
    screenshot          Return base64 screenshot in json object with keys: 'data' (base64 png),
                        'tab' (tab id of visible tab), 'window' (window id of visible tab), 'api'
                        (prefix of client api). Optionally target a specific tab ID.
    search              Search across your indexed tabs using sqlite fts5 plugin.
    query               Filter tabs using chrome.tabs api.
    index               Index the text from browser's tabs. Text is put into sqlite fts5 table.
    new                 Open new tab with the Google search results of the arguments that follow.
                        One positional argument is required: <prefix>.<window_id> OR <client>. If
                        window_id is not specified, URL will be opened in the active window of the
                        specifed client
    open                Open URLs from arguments or stdin (one URL per line). The optional first
                        argument is <prefix>.<window_id> OR <client>. If window_id is not
                        specified, URLs will be opened in the active window of the specified
                        client. If no client is specified, the first ready client is used. If
                        window_id is 0, URLs will be opened in new window.
    navigate            Navigate to URLs. There are two ways to specify tab ids and URLs: 1.
                        stdin: lines with pairs of "tab_id<tab>url" 2. arguments: brotab navigate
                        <tab_id> "<url>", e.g. brotab navigate b.20.1 "https://google.com". Stdin
                        has the priority.
    update              Update tabs state, e.g. URL. There are two ways to specify updates: 1.
                        stdin, pass JSON of the form: [{"tab_id": "b.20.130", "properties":
                        {"url": "http://www.google.com"}}] Where "properties" can be anything
                        defined here:
                        https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/API
                        /tabs/update. 2. arguments, e.g.: brotab update -tabId b.1.862
                        -url="http://www.google.com" +muted
    words               Show sorted unique words from all active tabs of all clients or from
                        specified tabs. This is a helper for webcomplete plugin that helps
                        complete words from the browser
    text                Show text from the given tabs, or every tab with 'all'
    html                Show html from the given tabs, or every tab with 'all'
    dup                 Display reminder on how to show duplicate tabs using command-line tools
    windows             Display available prefixes and window IDs, along with the number of tabs
                        in every window
    clients             Display available browser clients (mediators), their prefixes and address
                        (host:port), native app PIDs, and browser names
    install             Configure browser settings to use brotab mediator (native messaging app)

Options:
  -h, --help            show this help message and exit
  --target TARGET_HOSTS
                        Target hosts IP:Port
  --client, --browser CLIENT_SELECTOR
                        Target client prefix or browser name
  --firefox             Target Firefox clients
  --chrome              Target Chrome clients
  --chromium            Target Chromium clients
  --brave               Target Brave clients
  -j, --json            Pretty JSON output (colored on terminals)
  --debug               Print debug details for command failures
  --no-wrap             Disable wrapping of table columns
```

### Examples

```bash
# List tabs whose title or URL contains "github"
brotab list github

# Which tabs are making noise right now?
brotab list --playing

# Mute the first audible tab, or close all of them
brotab mute --playing
brotab close --playing

# Close all unpinned YouTube tabs (run the same filters with "query" first to preview)
brotab query -url 'https://www.youtube.com/*' -pinned
brotab close -url 'https://www.youtube.com/*' -pinned

# Pause media in a tab picked by title/URL fragment
brotab pause youtube

# Screenshot a specific tab after waiting two seconds
brotab screenshot --wait 2 --raw b.1.862 > tab.png

# Run JavaScript in a tab; the last expression's value is printed as JSON
brotab js b.1.862 'document.title'
brotab js b.1.862 '[...document.links].map(a => a.href)'
brotab js --raw b.1.862 'document.querySelector("h1").innerText'
echo 'new Promise(r => setTimeout(() => r(location.href), 500))' | brotab js b.1.862
```

#### Reading pages (`brotab text`, `brotab html`)

`brotab text <tab>` and `brotab html <tab>` print `id <TAB> title <TAB> url <TAB> content`
for the tabs given (ids such as `a.1.2`, or a title or URL fragment). Without a tab they
are an error: reading every open tab has to be asked for, with `brotab text all` or
`brotab text --all` (likewise for `html`). This stops a script or an LLM from dumping all
open pages by leaving out the tab id. `brotab index` still indexes every tab.

#### Running JavaScript (`brotab js`)

In Chrome, `brotab js` uses the `chrome.userScripts` API (Chrome 135 or
later). Chrome only allows it after you switch on **Allow user scripts** on
the BroTab extension's details page in `chrome://extensions`; until then
`brotab js` reports that the API is not available. `--world user` (the
default) runs in an isolated world that sees the page's DOM but not its
JavaScript variables, and is not blocked by the page's Content-Security-Policy;
`--world main` runs in the page's own context. In Firefox the code runs as a
content script.

Anything that can reach the mediator on localhost can then run code in your
logged-in pages, so only switch the setting on where you want that. The
mediator stops waiting for the browser's reply after about nine seconds.

#### Audit log (`brotab log`)

Everything done through brotab is logged by the mediator, always: page loads
(`open`, `new`, `navigate`, and pages that load in a tab brotab has touched,
e.g. after a `js` click), page reads (`list`, `query`, `text`, `html`,
`words`, `screenshot`) and page manipulations (`js` with its full code,
`close`, `move`, `update`, `activate`, media control). There is no option,
environment variable or setting that turns it off.

* Each request is written to the log **before** it is carried out, and its
  outcome (status, which pages were read with URL, title, length, sha256 and
  a 300-character preview; the `js` result and the tab it ran in) after it.
  If the log cannot be written, the mediator **refuses the request**.
* The log is `~/.local/state/brotab/audit.jsonl` (JSON lines, mode 0600). The
  mediator is started by the browser, outside any sandbox, so a sandboxed
  client such as an LLM running `bt` cannot edit the log or bypass it by
  calling the mediator's HTTP port directly. Who called (command line,
  directory, session ids such as `CLAUDE_CODE_SESSION_ID`) is sent by the
  `bt` client and marked as self-reported.
* Page loads in watched tabs are collected from the extension after each
  request, so loads that happen after the last request are logged with the
  next one.
* `brotab log` shows the last 40 entries; `-n N`, `--kind load|read|manipulate|event|meta`,
  `--grep TEXT`, and `-j` for the raw JSON.

Optional, broader logging goes in `~/.config/brotab/audit.json` (it can only
add to the log):

```json
{"meta": true, "content": "full", "watch_all_tabs": true}
```

`meta` also logs internal calls (`get_pid`, `get_browser`, ...); `content:
"full"` stores everything read instead of previews (screenshots are never
stored); `watch_all_tabs` logs page loads in every tab, including your own
browsing.

## Installation

### Standard (`uv`)

1. Install command-line client:

```bash
uv tool install brotab
```

2. Install native app manifests:

```bash
brotab install
```

3. Install Browser extension:

* **Firefox**: the brotab 2 extension is not published on addons.mozilla.org yet.  Load `brotab/extension/firefox` as a temporary add-on from `about:debugging`.
* **Chrome/Brave/Chromium**: the brotab 2 extension is not published in the Chrome Web Store yet.  Enable developer mode in `chrome://extensions` and use "Load unpacked" on `brotab/extension/chrome`.
* **Either browser, signed**: the extension of the [bruvtab](https://github.com/pschmitt/bruvtab) fork is published on [addons.mozilla.org](https://addons.mozilla.org/en-US/firefox/addon/469b5c80160a48cda84c/) and in the Chrome Web Store.  `brotab install` also registers a `bruvtab_mediator` native host, so that extension works with brotab too (not for installs from the Nix flake).  Extension fixes and features made in brotab do not reach it: `brotab words`, for one, returns nothing with the Chrome Web Store version.

### Shell completions

BroTab ships dynamic completions for **bash** and **zsh** via `argcomplete`.

For `pipx`, `uv tool`, or `pip` installs, enable them in your shell:

```bash
eval "$(register-python-argcomplete --shell bash brotab)"
eval "$(register-python-argcomplete --shell zsh brotab)"
```

The Nix package installs completion files into the standard locations:

* `share/bash-completion/completions/brotab`
* `share/zsh/site-functions/_brotab`

### NixOS / Home Manager

Add `brotab` as an input to your flake.  The package installs the native
messaging host manifests for Firefox and Chromium, and the unpacked extension
sources under `lib/brotab/extensions/`.

```nix
{
  home.packages = [ inputs.brotab.packages.${pkgs.system}.brotab ];
  programs.firefox.nativeMessagingHosts = [ inputs.brotab.packages.${pkgs.system}.brotab ];
}
```

## Development

### Setup

```bash
# Setup virtual environment and install dependencies
uv sync --all-extras
```

```bash
# Install native manifests for testing
brotab install --tests
```

### Testing

Run all tests:

```bash
just test-all
```

Or run individual suites:

```bash
just unit-test
just smoke-test
just integration-test  # Requires Docker
```

## Related Projects

* [TabFS](https://github.com/osnr/TabFS) -- mounts tabs info a filesystem using FUSE
* [dudetab](https://github.com/CRImier/dudetab) -- collection of useful scripts on top of brotab
* [ulauncher-brotab](https://github.com/brpaz/ulauncher-brotab) -- Ulauncher extension for brotab
* [cmp-bruvtab](https://github.com/pschmitt/cmp-bruvtab) -- bruvtab completion for nvim-cmp (written for the fork)

## Authors

* **Yuri Bochkarev** ([@balta2ar](https://github.com/balta2ar)) - Original creator
* **Philipp Schmitt** ([@pschmitt](https://github.com/pschmitt)) - bruvtab fork

## License

MIT
