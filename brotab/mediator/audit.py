"""
Audit log of everything done through the mediator: page loads, page reads and
page manipulations.

The core log is ALWAYS ON and has no switch: no option, environment variable
or setting turns it off.  Each request is written to the log *before* it is
carried out; if that write fails, the request is refused (fail closed).  The
outcome follows as a second entry with the same "id".

The log lives at ~/.local/state/brotab/audit.jsonl (one JSON object per line,
mode 0600).  It is written by the mediator, which the browser starts outside
any sandbox, so a sandboxed client (e.g. an LLM running `bt` inside
terminal-wrapper, where ~/.local is read-only) cannot edit or remove it, and
cannot bypass it by talking to the mediator's HTTP port directly.

Optional, broader logging is configured in ~/.config/brotab/audit.json, e.g.

    {"meta": true, "content": "full", "watch_all_tabs": true}

  meta            also log internal calls (get_pid, get_browser, ...)
  content         "preview" (default: length, sha256 and the first 300
                  characters of what was read) or "full" (everything read)
  watch_all_tabs  log page loads in every tab, not only tabs bt has touched

The config can only add to the log; nothing in it can turn the core log off.
"""
import fcntl
import hashlib
import json
import os
import time
import uuid
from datetime import datetime
from datetime import timezone
from typing import Optional

from brotab.mediator.log import mediator_logger

AUDIT_PATH = os.path.expanduser('~/.local/state/brotab/audit.jsonl')
CONFIG_PATH = os.path.expanduser('~/.config/brotab/audit.json')
CALLER_HEADER = 'X-Brotab-Caller'
PREVIEW_CHARS = 300
MAX_CODE_CHARS = 200_000

READ = 'read'
LOAD = 'load'
MANIPULATE = 'manipulate'
META = 'meta'
EVENT = 'event'

KINDS = {
    'list_tabs': READ, 'query_tabs': READ, 'list_tab_groups': READ,
    'query_tab_groups': READ, 'get_active_tabs': READ, 'get_screenshot': READ,
    'get_words': READ, 'get_text': READ, 'get_html': READ,
    'open_urls': LOAD, 'new_tab': LOAD,
    'run_js': MANIPULATE, 'close_tabs': MANIPULATE, 'move_tabs': MANIPULATE,
    'update_tabs': MANIPULATE, 'activate_tab': MANIPULATE,
    'media_control': MANIPULATE, 'shutdown': MANIPULATE,
    'root_handler': META, 'get_pid': META, 'get_browser': META,
    'get_version': META, 'echo': META,
}

# Fields of POST requests (multipart "files") worth recording.
REQUEST_FIELDS = ('urls', 'updates', 'tab_id', 'code', 'world')


class AuditUnavailable(Exception):
    pass


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def kind_of(endpoint: Optional[str], fields: dict) -> str:
    kind = KINDS.get(endpoint or '', MANIPULATE)  # unknown routes count as manipulations
    if endpoint == 'update_tabs' and 'url' in (fields.get('updates') or ''):
        kind = LOAD  # bt navigate = update_tabs with a url
    return kind


def _digest(text: str) -> dict:
    data = text.encode('utf8', 'replace')
    return {'length': len(text), 'sha256': hashlib.sha256(data).hexdigest()}


def _content(text: str, mode: str) -> dict:
    out = _digest(text)
    if mode == 'full':
        out['content'] = text
    else:
        out['preview'] = text[:PREVIEW_CHARS]
    return out


def _browser_profile() -> dict:
    """Which browser profile started this mediator: look up the process tree
    for a --user-data-dir argument (the browser starts the native host)."""
    pid = os.getppid()
    for _ in range(4):
        try:
            with open('/proc/%d/cmdline' % pid, 'rb') as f:
                argv = f.read().decode('utf8', 'replace').split('\0')
            with open('/proc/%d/stat' % pid) as f:
                ppid = int(f.read().rsplit(')', 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
        for arg in argv:
            if arg.startswith('--user-data-dir='):
                return {'browser_pid': pid, 'user_data_dir': arg.split('=', 1)[1]}
        if argv and any(name in os.path.basename(argv[0]) for name in ('chrome', 'chromium', 'brave', 'firefox')):
            return {'browser_pid': pid, 'user_data_dir': None, 'browser_cmd': os.path.basename(argv[0])}
        pid = ppid
    return {}


class AuditLog:
    def __init__(self, path: str = None, config_path: str = None):
        # Fixed locations; only code (the tests) can pass others.
        self.path = path or AUDIT_PATH
        self.config_path = config_path or CONFIG_PATH
        self.mediator = {'pid': os.getpid(), **_browser_profile()}

    # -- configuration (optional, can only broaden) -------------------------
    def config(self) -> dict:
        try:
            with open(self.config_path, encoding='utf8') as f:
                cfg = json.load(f)
            return cfg if isinstance(cfg, dict) else {}
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as e:
            mediator_logger.error('Ignoring unreadable audit config %s: %s', self.config_path, e)
            return {}

    def content_mode(self) -> str:
        return 'full' if self.config().get('content') == 'full' else 'preview'

    # -- writing -------------------------------------------------------------
    def write(self, entry: dict) -> None:
        """Append one entry. Raises AuditUnavailable if it cannot be written."""
        entry = {'ts': now_iso(), **entry}
        line = json.dumps(entry, ensure_ascii=False, default=str) + '\n'
        try:
            os.makedirs(os.path.dirname(self.path), mode=0o700, exist_ok=True)
            fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)  # several mediators (browsers) share the file
                os.write(fd, line.encode('utf8'))
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError as e:
            raise AuditUnavailable('cannot write audit log %s: %s' % (self.path, e))

    def start(self, port: int) -> None:
        try:
            self.write({'kind': META, 'event': 'mediator_start', 'port': port,
                        'mediator': self.mediator, 'config': self.config()})
        except AuditUnavailable as e:
            # Requests will be refused until the log can be written.
            mediator_logger.error('%s', e)

    # -- request / result ----------------------------------------------------
    def wants(self, kind: str) -> bool:
        return kind != META or bool(self.config().get('meta'))

    def request_entry(self, audit_id: str, kind: str, endpoint: str, method: str,
                      path: str, args: dict, fields: dict, caller: Optional[str], port: int) -> dict:
        entry = {'id': audit_id, 'phase': 'request', 'kind': kind, 'endpoint': endpoint,
                 'method': method, 'path': path, 'port': port, 'mediator_pid': self.mediator['pid']}
        if args:
            entry['args'] = args
        recorded = {}
        for name, value in fields.items():
            if name == 'code':
                recorded['code'] = value[:MAX_CODE_CHARS]
                if len(value) > MAX_CODE_CHARS:
                    recorded['code_truncated'] = len(value)
            elif name == 'urls':
                recorded['urls'] = value.splitlines()
            elif name == 'updates':
                try:
                    recorded['updates'] = json.loads(value)
                except ValueError:
                    recorded['updates'] = value
            else:
                recorded[name] = value
        if recorded:
            entry['fields'] = recorded
        entry['caller'] = self._caller(caller)
        return entry

    @staticmethod
    def _caller(header: Optional[str]) -> dict:
        if not header:
            return {'reported': None}
        try:
            return {'reported': json.loads(header), 'note': 'self-reported by the client'}
        except ValueError:
            return {'reported': header[:2000], 'note': 'self-reported by the client'}

    def result_entry(self, audit_id: str, kind: str, endpoint: str, status: int,
                     started: float, body: str) -> dict:
        entry = {'id': audit_id, 'phase': 'result', 'kind': kind, 'endpoint': endpoint,
                 'status': status, 'ms': round((time.time() - started) * 1000)}
        entry.update(self.summarise(endpoint, body))
        return entry

    def summarise(self, endpoint: str, body: str) -> dict:
        mode = self.content_mode()
        if endpoint in ('get_text', 'get_html'):
            pages = []
            for line in body.splitlines():
                parts = line.split('\t', 3)
                page = {'tab': parts[0]}
                if len(parts) > 1:
                    page['title'] = parts[1]
                if len(parts) > 2:
                    page['url'] = parts[2]
                page.update(_content(parts[3] if len(parts) > 3 else '', mode))
                pages.append(page)
            return {'pages': pages}
        if endpoint == 'get_screenshot':
            return {'response': _digest(body)}  # never store image data
        if endpoint == 'run_js':
            try:
                reply = json.loads(body)
            except ValueError:
                return {'response': _content(body, mode)}
            out = {}
            if isinstance(reply, dict):
                if 'tab' in reply:
                    out['tab'] = reply['tab']
                if 'error' in reply:
                    out['error'] = reply['error']
                if 'frameId' in reply:
                    out['frameId'] = reply['frameId']
                if 'result' in reply:
                    out['result'] = _content(json.dumps(reply['result'], ensure_ascii=False), mode)
            return out or {'response': _content(body, mode)}
        if endpoint in ('list_tabs', 'query_tabs', 'list_tab_groups', 'query_tab_groups'):
            lines = [line for line in body.splitlines() if line]
            out = {'count': len(lines)}
            if mode == 'full':
                out['lines'] = lines
            return out
        return {'response': _content(body, mode)}

    def events_entry(self, events: list) -> dict:
        return {'kind': EVENT, 'event': 'page_loads', 'mediator_pid': self.mediator['pid'],
                'events': events}


def new_id() -> str:
    return uuid.uuid4().hex[:16]
