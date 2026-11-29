import io
import json
import os
from unittest.mock import Mock, patch

from brotab.mediator.audit import AuditLog
from brotab.mediator.http_server import MediatorHttpServer


def make_server(tmp_path, config=None, remote_api=None):
    if config is not None:
        (tmp_path / 'audit.json').write_text(json.dumps(config))
    audit = AuditLog(path=str(tmp_path / 'state' / 'audit.jsonl'), config_path=str(tmp_path / 'audit.json'))
    remote_api = remote_api or Mock()
    remote_api.drain_events.return_value = {'events': []}
    with patch('brotab.mediator.http_server.make_server'):
        server = MediatorHttpServer('127.0.0.1', 4625, remote_api, 0.1, audit=audit)
    server.app.config['TESTING'] = True
    return server, remote_api, audit


def entries(audit):
    with open(audit.path) as f:
        return [json.loads(line) for line in f]


def post_js(server, code='document.title', tab_id='7', headers=None):
    data = {'tab_id': (io.BytesIO(tab_id.encode()), 'tab_id'),
            'code': (io.BytesIO(code.encode()), 'code'),
            'world': (io.BytesIO(b'USER_SCRIPT'), 'world')}
    return server.app.test_client().post('/run_js', data=data, content_type='multipart/form-data',
                                         headers=headers or {})


def test_mediator_start_is_logged_and_file_is_private(tmp_path):
    server, _, audit = make_server(tmp_path)
    first = entries(audit)[0]
    assert first['event'] == 'mediator_start' and first['port'] == 4625
    assert oct(os.stat(audit.path).st_mode & 0o777) == '0o600'


def test_run_js_logs_code_caller_and_result(tmp_path):
    server, remote_api, audit = make_server(tmp_path)
    remote_api.run_js.return_value = {'result': 'Hello', 'tab': {'url': 'https://example.org/', 'title': 'Ex'}}
    caller = json.dumps({'argv': ['bt', 'js', 'a.1.7', 'document.title'], 'cwd': '/x',
                         'env': {'CLAUDE_CODE_SESSION_ID': 'abc123'}})

    response = post_js(server, headers={'X-Brotab-Caller': caller})

    assert response.status_code == 200
    remote_api.run_js.assert_called_once_with(7, 'document.title', 'USER_SCRIPT', 'top')
    request, result = [e for e in entries(audit) if e.get('endpoint') == 'run_js']
    assert request['phase'] == 'request' and request['kind'] == 'manipulate'
    assert request['fields']['code'] == 'document.title'
    assert request['caller']['reported']['env']['CLAUDE_CODE_SESSION_ID'] == 'abc123'
    assert request['caller']['note'] == 'self-reported by the client'
    assert result['phase'] == 'result' and result['id'] == request['id']
    assert result['tab']['url'] == 'https://example.org/'
    assert result['result']['preview'] == '"Hello"'


def test_request_is_refused_when_log_cannot_be_written(tmp_path):
    server, remote_api, audit = make_server(tmp_path)
    os.remove(audit.path)
    os.rmdir(os.path.dirname(audit.path))
    open(os.path.dirname(audit.path), 'w').close()  # a file where the log directory should be

    response = post_js(server)

    assert response.status_code == 503
    assert b'audit log' in response.data
    remote_api.run_js.assert_not_called()


def test_get_text_logs_each_page_with_preview(tmp_path):
    server, remote_api, audit = make_server(tmp_path)
    remote_api.get_text.return_value = ['1.7\tTitle\thttps://example.org/\t' + 'x' * 1000]

    server.app.test_client().get('/get_text?tab_id=7')

    result = [e for e in entries(audit) if e.get('phase') == 'result'][-1]
    page = result['pages'][0]
    assert page['url'] == 'https://example.org/' and page['title'] == 'Title'
    assert page['length'] == 1000 and len(page['preview']) == 300 and 'content' not in page
    assert [e for e in entries(audit) if e.get('phase') == 'request'][-1]['kind'] == 'read'


def test_full_content_mode_from_config(tmp_path):
    server, remote_api, audit = make_server(tmp_path, config={'content': 'full'})
    remote_api.get_text.return_value = ['1.7\tT\thttps://e/\t' + 'y' * 1000]

    server.app.test_client().get('/get_text?tab_id=7')

    page = [e for e in entries(audit) if e.get('phase') == 'result'][-1]['pages'][0]
    assert page['content'] == 'y' * 1000


def test_navigate_counts_as_load(tmp_path):
    server, remote_api, audit = make_server(tmp_path)
    remote_api.update_tabs.return_value = ['1.7']
    updates = json.dumps([{'tab_id': 7, 'properties': {'url': 'https://example.org/'}}])

    server.app.test_client().post('/update_tabs', data={'updates': (io.BytesIO(updates.encode()), 'updates')},
                                  content_type='multipart/form-data')

    request = [e for e in entries(audit) if e.get('phase') == 'request'][-1]
    assert request['kind'] == 'load'
    assert request['fields']['updates'][0]['properties']['url'] == 'https://example.org/'
    remote_api.update_tabs.assert_called_once()


def test_meta_calls_logged_only_when_configured(tmp_path):
    server, remote_api, audit = make_server(tmp_path)
    server.app.test_client().get('/get_pid')
    assert not [e for e in entries(audit) if e.get('endpoint') == 'get_pid']

    (tmp_path / 'b').mkdir()
    server2, _, audit2 = make_server(tmp_path / 'b', config={'meta': True})
    server2.app.test_client().get('/get_pid')
    assert [e for e in entries(audit2) if e.get('endpoint') == 'get_pid']


def test_page_loads_are_drained_and_logged(tmp_path):
    server, remote_api, audit = make_server(tmp_path)
    remote_api.open_urls.return_value = ['1.42']
    remote_api.drain_events.return_value = {'events': [
        {'ts': 't', 'event': 'loaded', 'tab_id': 42, 'url': 'https://example.org/', 'title': 'Ex'}]}

    server.app.test_client().post('/open_urls/1', data={'urls': (io.BytesIO(b'https://example.org/'), 'urls')},
                                  content_type='multipart/form-data')

    remote_api.drain_events.assert_called_once_with([42], False)
    loads = [e for e in entries(audit) if e.get('event') == 'page_loads']
    assert loads and loads[0]['events'][0]['url'] == 'https://example.org/'
    request = [e for e in entries(audit) if e.get('endpoint') == 'open_urls' and e.get('phase') == 'request'][0]
    assert request['kind'] == 'load' and request['fields']['urls'] == ['https://example.org/']


def test_old_extension_without_events_is_tolerated(tmp_path):
    server, remote_api, audit = make_server(tmp_path)
    remote_api.drain_events.return_value = {'error': 'Unknown command: drain_events'}
    remote_api.list_tabs.return_value = ['1.7\tT\thttps://e/']

    client = server.app.test_client()
    assert client.get('/list_tabs').status_code == 200
    assert client.get('/list_tabs').status_code == 200
    assert remote_api.drain_events.call_count == 1  # not asked again


def test_client_sends_caller_header():
    from brotab import api
    api._caller_header = None
    seen = {}

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(request, timeout):
        seen['caller'] = request.get_header('X-brotab-caller')
        return FakeResponse(b'ok')

    with patch('brotab.api.urlopen', fake_urlopen):
        api.HttpClient().get('/list_tabs')
    caller = json.loads(seen['caller'])
    assert caller['cwd'] == os.getcwd() and 'argv' in caller


def test_bt_log_formats_entries(tmp_path, capsys):
    from brotab.main import run_commands
    server, remote_api, audit = make_server(tmp_path)
    remote_api.run_js.return_value = {'result': 1, 'tab': {'url': 'https://example.org/', 'title': 'Ex'}}
    post_js(server, code='1+0')
    out = io.BytesIO()
    with patch('brotab.main.stdout_buffer_write', out.write):
        assert run_commands(['log', '--file', audit.path, '--kind', 'manipulate']) == 0
    text = out.getvalue().decode()
    assert 'run_js' in text and '1+0' in text and 'in https://example.org/' in text
    assert 'mediator_start' not in text
