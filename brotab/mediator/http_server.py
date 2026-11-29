import os
import time
from json import dumps
from json import loads
from threading import Thread
from urllib.parse import unquote_plus
from wsgiref.simple_server import make_server

from flask import Flask
from flask import Response
from flask import g
from flask import request

from brotab.mediator.audit import AuditLog
from brotab.mediator.audit import AuditUnavailable
from brotab.mediator.audit import CALLER_HEADER
from brotab.mediator.audit import META
from brotab.mediator.audit import REQUEST_FIELDS
from brotab.mediator.audit import kind_of
from brotab.mediator.audit import new_id

from brotab.mediator.const import DEFAULT_GET_HTML_DELIMITER_REGEX
from brotab.mediator.const import DEFAULT_GET_HTML_REPLACE_WITH
from brotab.mediator.const import DEFAULT_GET_TEXT_DELIMITER_REGEX
from brotab.mediator.const import DEFAULT_GET_TEXT_REPLACE_WITH
from brotab.mediator.const import DEFAULT_GET_WORDS_JOIN_WITH
from brotab.mediator.const import DEFAULT_GET_WORDS_MATCH_REGEX
from brotab.mediator.log import mediator_logger
from brotab.mediator.remote_api import BrowserRemoteAPI
from brotab.mediator.runner import Runner
from brotab.mediator.support import is_valid_integer
from brotab.mediator.transport import TransportError
from brotab.utils import decode_query


class MediatorHttpServer:
    def __init__(self, host: str, port: int, remote_api: BrowserRemoteAPI, poll_interval: float,
                 audit: AuditLog = None):
        self.host: str = host
        self.port: int = port
        self.remote_api: BrowserRemoteAPI = remote_api
        self.pid: int = os.getpid()
        # The audit log is always on: there is no way to construct a server without one.
        self.audit: AuditLog = audit if audit is not None else AuditLog()
        self._events_supported = True
        self.app = Flask(__name__)
        self.http_server = make_server(host=host, port=port, app=self.app)
        self._setup_routes()

        def serve():
            mediator_logger.info('Serving mediator on %s:%s', host, port)
            self.http_server.serve_forever(poll_interval=poll_interval)

        def shutdown(join: bool):
            mediator_logger.info('Closing mediator http server on %s:%s', host, port)
            self.http_server.server_close()
            mediator_logger.info('Shutting down mediator http server on %s:%s', host, port)
            thread = Thread(target=self.http_server.shutdown)
            thread.daemon = True
            thread.start()
            if join:
                thread.join()
            mediator_logger.info('Done shutting down mediator (is_alive=%s) http server on %s:%s',
                                 thread.is_alive(), host, port)

        self.run = Runner(serve, shutdown)

    def _setup_routes(self) -> None:
        mediator_logger.info('Starting mediator http server on %s:%s pid=%s', self.host, self.port, self.pid)
        self.audit.start(self.port)
        self.app.before_request(self._audit_request)
        self.app.after_request(self._audit_result)
        self.app.register_error_handler(ConnectionError, self.error_handler)
        self.app.register_error_handler(TimeoutError, self.error_handler)
        self.app.register_error_handler(ValueError, self.error_handler)
        self.app.register_error_handler(TransportError, self.error_handler)
        self.app.route('/', methods=['GET'])(self.root_handler)
        self.app.route('/shutdown', methods=['GET'])(self.shutdown)
        self.app.route('/list_tabs', methods=['GET'])(self.list_tabs)
        self.app.route('/query_tabs/<query_info>', methods=['GET'])(self.query_tabs)
        self.app.route('/list_tab_groups', methods=['GET'])(self.list_tab_groups)
        self.app.route('/query_tab_groups/<query_info>', methods=['GET'])(self.query_tab_groups)
        self.app.route('/move_tabs/<move_triplets>', methods=['GET'])(self.move_tabs)
        self.app.route('/open_urls/<int:window_id>', methods=['POST'])(self.open_urls)
        self.app.route('/update_tabs', methods=['POST'])(self.update_tabs)
        self.app.route('/media_control/<int:window_id>/<int:tab_id>/<action>', methods=['GET'])(self.media_control)
        self.app.route('/open_urls', methods=['POST'])(self.open_urls)
        self.app.route('/close_tabs/<tab_ids>', methods=['GET'])(self.close_tabs)
        self.app.route('/new_tab/<query>', methods=['GET'])(self.new_tab)
        self.app.route('/activate_tab/<int:tab_id>', methods=['GET'])(self.activate_tab)
        self.app.route('/get_active_tabs', methods=['GET'])(self.get_active_tabs)
        self.app.route('/get_screenshot', methods=['GET'])(self.get_screenshot)
        self.app.route('/get_words/<string:tab_id>', methods=['GET'])(self.get_words)
        self.app.route('/get_words', methods=['GET'])(self.get_words)
        self.app.route('/get_text', methods=['GET'])(self.get_text)
        self.app.route('/get_html', methods=['GET'])(self.get_html)
        self.app.route('/run_js', methods=['POST'])(self.run_js)
        self.app.route('/get_pid', methods=['GET'])(self.get_pid)
        self.app.route('/get_browser', methods=['GET'])(self.get_browser)
        self.app.route('/get_version', methods=['GET'])(self.get_version)
        self.app.route('/echo', methods=['GET'])(self.echo)

    # -- audit log (always on; see brotab/mediator/audit.py) -----------------
    def _audit_request(self):
        fields = {}
        for name in REQUEST_FIELDS:
            value = request.files.get(name)
            if value is not None:
                data = value.stream.read()
                value.stream.seek(0)  # the route handler reads it again
                fields[name] = data.decode('utf8', 'replace')
        endpoint = request.endpoint
        kind = kind_of(endpoint, fields)
        g.audit = None
        if not self.audit.wants(kind):
            return None
        audit_id = new_id()
        entry = self.audit.request_entry(audit_id, kind, endpoint, request.method, request.path,
                                         request.args.to_dict(), fields,
                                         request.headers.get(CALLER_HEADER), self.port)
        try:
            self.audit.write(entry)
        except AuditUnavailable as e:
            mediator_logger.error('Refusing %s: %s', request.path, e)
            return Response('ERROR: request refused, the brotab audit log cannot be written: %s' % e,
                            status=503)
        g.audit = (audit_id, kind, endpoint, time.time())
        return None

    def _audit_result(self, response):
        info = getattr(g, 'audit', None)
        if not info:
            return response
        audit_id, kind, endpoint, started = info
        body = '' if response.direct_passthrough else response.get_data(as_text=True)
        try:
            self.audit.write(self.audit.result_entry(audit_id, kind, endpoint, response.status_code,
                                                     started, body))
        except AuditUnavailable as e:
            mediator_logger.error('Could not log the result of %s: %s', audit_id, e)
        if kind != META and endpoint != 'shutdown' and body != '<ERROR>':
            self._drain_events(endpoint, body)
        return response

    def _drain_events(self, endpoint, body):
        """Collect the page loads the extension saw in watched tabs (tabs bt has
        touched, or all tabs with watch_all_tabs) and log them."""
        if not self._events_supported:
            return
        watch = []
        if endpoint in ('open_urls', 'new_tab'):
            for line in body.splitlines():
                last = line.strip().rsplit('.', 1)[-1]
                if is_valid_integer(last):
                    watch.append(int(last))
        try:
            reply = self.remote_api.drain_events(watch, bool(self.audit.config().get('watch_all_tabs')))
        except Exception as e:
            mediator_logger.error('drain_events failed: %s', e)
            return
        if isinstance(reply, dict) and 'error' in reply:
            mediator_logger.info('Extension does not report page loads (%s)', reply['error'])
            self._events_supported = False
            return
        events = reply.get('events') if isinstance(reply, dict) else None
        if events:
            try:
                self.audit.write(self.audit.events_entry(events))
            except AuditUnavailable as e:
                mediator_logger.error('Could not log page loads: %s', e)

    def error_handler(self, e: Exception):
        mediator_logger.exception('Shutting down mediator http server due to exception: %s', e)
        # can't wait for shutdown here because we're processing a request right now,
        # we will get deadlocked if we wait (join=True)
        self.run.shutdown(join=False)
        return '<ERROR>'

    def root_handler(self):
        links = []
        for rule in self.app.url_map.iter_rules():
            methods = ','.join(rule.methods)
            line = '{0}\t{1}\t{2}'.format(rule.endpoint, methods, rule)
            links.append(line)
        return '\n'.join(links)

    def shutdown(self):
        # can't wait for shutdown here because we're processing a request right now,
        # we will get deadlocked if we wait (join=True)
        self.run.shutdown(join=False)
        return 'OK'

    def list_tabs(self):
        tabs = self.remote_api.list_tabs()
        return '\n'.join(tabs)

    def query_tabs(self, query_info):
        tabs = self.remote_api.query_tabs(query_info)
        return '\n'.join(tabs)

    def list_tab_groups(self):
        groups = self.remote_api.list_tab_groups()
        return '\n'.join(groups)

    def query_tab_groups(self, query_info):
        groups = self.remote_api.query_tab_groups(query_info)
        return '\n'.join(groups)

    def move_tabs(self, move_triplets):
        try:
            result = self.remote_api.move_tabs(unquote_plus(move_triplets))
            if result and result.startswith('ERROR:'):
                mediator_logger.error('Move tabs failed: %s', result)
                return result
            return result
        except Exception as e:
            mediator_logger.exception('Exception in move_tabs: %s', e)
            return f'ERROR: {str(e)}'

    def open_urls(self, window_id=None):
        urls = request.files.get('urls')
        if urls is None:
            return 'ERROR: Please provide urls file in the request'
        urls = urls.stream.read().decode('utf8').splitlines()
        mediator_logger.info('Open urls (window_id = %s): %s', window_id, urls)
        result = self.remote_api.open_urls(urls, window_id)
        mediator_logger.info('Open urls result: %s', str(result))
        return '\n'.join(result)

    def update_tabs(self):
        updates = request.files.get('updates')
        if updates is None:
            return 'ERROR: Please provide updates in the request'
        updates = loads(updates.stream.read().decode('utf8'))
        mediator_logger.info('Sending tab updates: %s', updates)
        result = self.remote_api.update_tabs(updates)
        mediator_logger.info('Update tabs result: %s', str(result))
        return '\n'.join(result)

    def media_control(self, window_id, tab_id, action):
        result = self.remote_api.media_control(window_id, tab_id, action)
        if isinstance(result, dict):
            return dumps(result)
        return '\n'.join(result)

    def close_tabs(self, tab_ids):
        return self.remote_api.close_tabs(tab_ids)

    def new_tab(self, query):
        return self.remote_api.new_tab(query)

    def activate_tab(self, tab_id):
        focused = bool(request.args.get('focused', False))
        self.remote_api.activate_tab(tab_id, focused)
        return 'OK'

    def get_active_tabs(self):
        return self.remote_api.get_active_tabs()

    def get_screenshot(self):
        tab_id = request.args.get('tab_id')
        tab_id = int(tab_id) if is_valid_integer(tab_id) else None
        wait = request.args.get('wait', 0, type=float)
        return self.remote_api.get_screenshot(tab_id, wait)

    def get_words(self, tab_id=None):
        tab_id = int(tab_id) if is_valid_integer(tab_id) else None
        match_regex = request.args.get('match_regex', DEFAULT_GET_WORDS_MATCH_REGEX)
        join_with = request.args.get('join_with', DEFAULT_GET_WORDS_JOIN_WITH)
        words = self.remote_api.get_words(tab_id,
                                          decode_query(match_regex),
                                          decode_query(join_with))
        mediator_logger.info('words for tab_id %s (match_regex %s, join_with %s): %s',
                             tab_id, match_regex, join_with, words)
        return '\n'.join(words)

    def get_text(self):
        tab_id = request.args.get('tab_id')
        tab_id = int(tab_id) if is_valid_integer(tab_id) else None
        delimiter_regex = request.args.get('delimiter_regex', DEFAULT_GET_TEXT_DELIMITER_REGEX)
        replace_with = request.args.get('replace_with', DEFAULT_GET_TEXT_REPLACE_WITH)
        lines = self.remote_api.get_text(decode_query(delimiter_regex),
                                         decode_query(replace_with),
                                         tab_id)
        return '\n'.join(lines)

    def get_html(self):
        tab_id = request.args.get('tab_id')
        tab_id = int(tab_id) if is_valid_integer(tab_id) else None
        delimiter_regex = request.args.get('delimiter_regex', DEFAULT_GET_HTML_DELIMITER_REGEX)
        replace_with = request.args.get('replace_with', DEFAULT_GET_HTML_REPLACE_WITH)
        lines = self.remote_api.get_html(decode_query(delimiter_regex),
                                         decode_query(replace_with),
                                         tab_id)
        return '\n'.join(lines)

    def run_js(self):
        """POST form files: tab_id, code, world (USER_SCRIPT or MAIN), frames (top or all). Returns JSON."""
        def field(name, default=None):
            value = request.files.get(name)
            return value.stream.read().decode('utf8') if value is not None else default
        tab_id = field('tab_id')
        code = field('code')
        world = field('world', 'USER_SCRIPT')
        frames = field('frames', 'top')
        if not is_valid_integer(tab_id) or code is None:
            return dumps({'error': 'run_js needs an integer tab_id and code'})
        if world not in ('USER_SCRIPT', 'MAIN'):
            return dumps({'error': 'world must be USER_SCRIPT or MAIN, not %s' % world})
        if frames not in ('top', 'all'):
            return dumps({'error': 'frames must be top or all, not %s' % frames})
        result = self.remote_api.run_js(int(tab_id), code, world, frames)
        return dumps(result)

    def get_pid(self):
        mediator_logger.info('getting pid')
        return str(os.getpid())

    def get_browser(self):
        mediator_logger.info('getting browser name')
        return self.remote_api.get_browser()

    def get_version(self):
        mediator_logger.info('getting extension version')
        return self.remote_api.get_version()

    def echo(self):
        title = request.args.get('title', 'title')
        body = request.args.get('body', 'body')
        reply = ('<html><head><title>%s</title></head>'
                 '<body>%s</body></html>'
                 % (title, body))
        return reply
