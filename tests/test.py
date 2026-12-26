import json
import os
import shutil

import pytest

from ripgrepy import RipGrepNotFound, RipGrepOut, Ripgrepy

HERE = os.path.dirname(os.path.abspath(__file__))
LOL = os.path.join(HERE, 'lol')
TEST_LOL = os.path.join(HERE, 'test.lol')

FLAGS = ['--pre=sh', '--pre', '-e', '--', '--files', '-f', '--hostname-bin=id']


# builders that take no value; the flag is the method name with dashes
SWITCHES = [
    'auto_hybrid_regex', 'binary', 'block_buffered', 'byte_offset',
    'case_sensitive', 'count_matches', 'crlf', 'debug', 'files',
    'files_with_matches', 'files_without_match', 'fixed_strings', 'follow',
    'hidden', 'ignore_case', 'ignore_file_case_insensitive', 'invert_match',
    'json', 'line_buffered', 'line_number', 'line_regexp',
    'max_columns_preview', 'mmap', 'multiline', 'multiline_dotall',
    'no_config', 'no_filename', 'no_heading', 'no_ignore', 'no_ignore_dot',
    'no_ignore_global', 'no_ignore_messages', 'no_ignore_parent',
    'no_ignore_vcs', 'no_line_number', 'no_messages', 'no_mmap',
    'no_pcre2_unicode', 'no_unicode', 'null', 'null_data', 'one_file_system',
    'only_matching', 'passthru', 'pcre2', 'pcre2_version', 'pretty', 'quiet',
    'search_zip', 'smart_case', 'stats', 'text', 'trim',
    'type_list', 'unrestricted', 'vimgrep', 'with_filename', 'word_regexp',
]

BUILDERS = [(name, (), ['--' + name.replace('_', '-')]) for name in SWITCHES] + [
    ('after_context', (1,), ['--after-context', '1']),
    ('before_context', (2,), ['--before-context', '2']),
    ('context', (3,), ['--context', '3']),
    ('dfa_size_limit', ('10M',), ['--dfa-size-limit', '10M']),
    ('encoding', ('utf-8',), ['--encoding', 'utf-8']),
    ('engine', ('auto',), ['--engine', 'auto']),
    ('file', ('patterns',), ['--file', 'patterns']),
    ('glob', ('*.lol',), ['--glob', '*.lol']),
    ('iglob', ('*.LOL',), ['--iglob', '*.LOL']),
    ('ignore_file', ('ignores',), ['--ignore-file', 'ignores']),
    ('max_columns', (80,), ['--max-columns', '80']),
    ('max_count', (4,), ['--max-count', '4']),
    ('max_depth', (5,), ['--max-depth', '5']),
    ('max_filesize', ('1M',), ['--max-filesize', '1M']),
    ('path_separator', ('/',), ['--path-separator', '/']),
    ('path_seprator', ('/',), ['--path-separator', '/']),
    ('pre', ('cat',), ['--pre', 'cat']),
    ('pre_glob', ('*.gz',), ['--pre-glob', '*.gz']),
    ('regex_size_limit', ('10M',), ['--regex-size-limit', '10M']),
    ('regexp', ('foo',), ['--regexp', 'foo']),
    ('replace', ('bar',), ['--replace', 'bar']),
    ('sort', ('path',), ['--sort', 'path']),
    ('sortr', ('path',), ['--sortr', 'path']),
    ('threads', (2,), ['--threads', '2']),
    ('type_', ('py',), ['--type', 'py']),
    ('type_add', ('lol:*.lol',), ['--type-add', 'lol:*.lol']),
    ('type_clear', ('py',), ['--type-clear', 'py']),
    ('type_not', ('py',), ['--type-not', 'py']),
]

ALIASES = {
    'b': 'byte_offset', 's': 'case_sensitive', 'E': 'encoding', 'f': 'file',
    'l': 'files_with_matches', 'F': 'fixed_strings', 'L': 'follow', 'g': 'glob',
    'i': 'ignore_case', 'v': 'invert_match', 'n': 'line_number',
    'A': 'after_context', 'B': 'before_context', 'C': 'context',
    'x': 'line_regexp', 'M': 'max_columns', 'm': 'max_count', 'U': 'multiline',
    'I': 'no_filename', 'N': 'no_line_number', 'o': 'only_matching',
    'P': 'pcre2', 'p': 'pretty', 'q': 'quiet', 'e': 'regexp', 'r': 'replace',
    'z': 'search_zip', 'S': 'smart_case', 'a': 'text', 'j': 'threads',
    'T': 'type_not', 'u': 'unrestricted', 'H': 'with_filename',
    'w': 'word_regexp', 'run_rg': 'run',
}


@pytest.fixture(autouse=True)
def no_user_config(monkeypatch):
    monkeypatch.delenv('RIPGREP_CONFIG_PATH', raising=False)


@pytest.fixture
def tree(tmp_path):
    for name in ('a.py', 'b.txt', '.hidden.txt', 'sub/c.txt'):
        file = tmp_path / name
        file.parent.mkdir(exist_ok=True)
        file.write_text('needle\n')
    (tmp_path / 'other.txt').write_text('nothing here at all\n')
    return tmp_path


def matched_files(out, root):
    return [os.path.relpath(line, root) for line in out.as_string.splitlines()]


@pytest.fixture
def marker(tmp_path, monkeypatch):
    """Marker that exists only if rg ran a searched file through a shell."""
    marker = tmp_path / 'marker'
    (tmp_path / 'bait.txt').write_text('\n'.join([f'id > "{marker}"', *FLAGS, '']))
    # a path swallowed as a flag makes rg fall back to searching the cwd
    monkeypatch.chdir(tmp_path)
    return marker


def test_base():
    rg = Ripgrepy('lol', HERE).context(1).json().run()

    assert '"type":"context"' in rg.as_string
    assert {LOL, TEST_LOL} <= {m['data']['path']['text'] for m in rg.as_dict}
    assert {m['type'] for m in rg.as_dict} == {'match'}
    assert json.loads(rg.as_json) == rg.as_dict


@pytest.mark.parametrize('method, args, argv', BUILDERS, ids=[b[0] for b in BUILDERS])
def test_builder(method, args, argv):
    rg = Ripgrepy('lol', LOL)
    assert getattr(rg, method)(*args) is rg
    assert rg.command == ['rg', *argv]
    assert 'unrecognized flag' not in rg.run().as_string


@pytest.mark.parametrize('alias, method', ALIASES.items())
def test_alias(alias, method):
    rg = Ripgrepy('lol', LOL)
    assert getattr(rg, alias) == getattr(rg, method)


def test_chained_command_order():
    rg = Ripgrepy('lol', LOL).i().A(1).g('*.lol')
    rg.run()
    assert rg.command == [
        'rg', '--ignore-case', '--after-context', '1', '--glob', '*.lol', '--', 'lol', LOL,
    ]


@pytest.mark.parametrize('pattern, path, build, expected', [
    ('lol', LOL, lambda rg: rg, 'lol\nhttp://lol.com\n'),
    ('zzz', LOL, lambda rg: rg, ''),
    ('hello', TEST_LOL, lambda rg: rg.context(1), 'lolol\nhello\nteststring\n'),
    ('hello', TEST_LOL, lambda rg: rg.after_context(1), 'hello\nteststring\n'),
    ('hello', TEST_LOL, lambda rg: rg.before_context(1), 'lolol\nhello\n'),
    ('l', LOL, lambda rg: rg.count_matches(), '4\n'),
    ('1+1=2', LOL, lambda rg: rg, ''),
    ('1+1=2', LOL, lambda rg: rg.fixed_strings(), '1+1=2\n'),
    ('HTTP', LOL, lambda rg: rg, ''),
    ('HTTP', LOL, lambda rg: rg.ignore_case(), 'http://lol.com\n'),
    ('HTTP', LOL, lambda rg: rg.ignore_case().case_sensitive(), ''),
    ('lol', LOL, lambda rg: rg.invert_match(), '1+1=2\n'),
    ('lol|me', TEST_LOL, lambda rg: rg.word_regexp(), 'check me\n'),
    ('lol', LOL, lambda rg: rg.line_regexp(), 'lol\n'),
    ('l.l', TEST_LOL, lambda rg: rg.only_matching(), 'lol\n'),
    ('lol', LOL, lambda rg: rg.max_count(1), 'lol\n'),
    ('hello', TEST_LOL, lambda rg: rg.line_number(), '2:hello\n'),
    ('hello', TEST_LOL, lambda rg: rg.line_number().no_line_number(), 'hello\n'),
    ('hello', TEST_LOL, lambda rg: rg.byte_offset(), '6:hello\n'),
    ('hello', TEST_LOL, lambda rg: rg.with_filename(), f'{TEST_LOL}:hello\n'),
    ('hello', TEST_LOL, lambda rg: rg.with_filename().null(), f'{TEST_LOL}\0hello\n'),
    ('hello', TEST_LOL, lambda rg: rg.vimgrep(), f'{TEST_LOL}:2:1:hello\n'),
    ('h(el+)o', TEST_LOL, lambda rg: rg.replace('<$1>'), '<ell>\n'),
    (r'hello\ntest', TEST_LOL, lambda rg: rg.multiline(), 'hello\nteststring\n'),
    ('hello.test', TEST_LOL, lambda rg: rg.multiline().multiline_dotall(),
     'hello\nteststring\n'),
    ('(?<=check )me', TEST_LOL, lambda rg: rg.pcre2(), 'check me\n'),
    ('1', LOL, lambda rg: rg.passthru(), 'lol\nhttp://lol.com\n1+1=2\n'),
    ('lol', LOL, lambda rg: rg.quiet(), ''),
], ids=[
    'basic', 'no_match', 'context', 'after_context', 'before_context',
    'count_matches', 'regex_by_default', 'fixed_strings', 'case_sensitive_by_default',
    'ignore_case', 'case_sensitive', 'invert_match', 'word_regexp', 'line_regexp',
    'only_matching', 'max_count', 'line_number', 'no_line_number', 'byte_offset',
    'with_filename', 'null', 'vimgrep', 'replace', 'multiline', 'multiline_dotall',
    'pcre2', 'passthru', 'quiet',
])
def test_search_output(pattern, path, build, expected):
    assert build(Ripgrepy(pattern, path)).run().as_string == expected


@pytest.mark.parametrize('pattern, expected', [
    ('needle', 'Needle\nneedle\n'),
    ('Needle', 'Needle\n'),
])
def test_smart_case(tmp_path, pattern, expected):
    file = tmp_path / 'case.txt'
    file.write_text('Needle\nneedle\n')
    assert Ripgrepy(pattern, str(file)).smart_case().run().as_string == expected


def test_encoding(tmp_path):
    file = tmp_path / 'latin1.txt'
    file.write_bytes('caf\xe9\n'.encode('latin-1'))
    assert Ripgrepy('caf\xe9', str(file)).run().as_string == ''
    assert Ripgrepy('caf\xe9', str(file)).encoding('latin1').run().as_string == 'caf\xe9\n'


def test_stats():
    assert '1 matched lines' in Ripgrepy('hello', TEST_LOL).stats().run().as_string


@pytest.mark.parametrize('build, expected', [
    (lambda rg: rg, ['a.py', 'b.txt', 'sub/c.txt']),
    (lambda rg: rg.hidden(), ['.hidden.txt', 'a.py', 'b.txt', 'sub/c.txt']),
    (lambda rg: rg.max_depth(1), ['a.py', 'b.txt']),
    (lambda rg: rg.glob('*.py'), ['a.py']),
    (lambda rg: rg.glob('!*.py'), ['b.txt', 'sub/c.txt']),
    (lambda rg: rg.glob('*.PY'), []),
    (lambda rg: rg.iglob('*.PY'), ['a.py']),
    (lambda rg: rg.type_('py'), ['a.py']),
    (lambda rg: rg.type_not('py'), ['b.txt', 'sub/c.txt']),
    (lambda rg: rg.type_add('foo:*.py').type_('foo'), ['a.py']),
    (lambda rg: rg.sortr('path'), ['sub/c.txt', 'b.txt', 'a.py']),
], ids=[
    'default', 'hidden', 'max_depth', 'glob', 'glob_exclude', 'glob_case_sensitive',
    'iglob', 'type', 'type_not', 'type_add', 'sortr',
])
def test_file_selection(tree, build, expected):
    # a later sortr() overrides this sort()
    rg = Ripgrepy('needle', str(tree)).files_with_matches().sort('path')
    assert matched_files(build(rg).run(), tree) == expected


def test_files_without_match(tree):
    out = Ripgrepy('needle', str(tree)).files_without_match().run()
    assert matched_files(out, tree) == ['other.txt']


def test_max_filesize(tree):
    out = Ripgrepy('needle|nothing', str(tree)).max_filesize('10').files_with_matches()
    assert 'other.txt' not in matched_files(out.run(), tree)


def test_ignore_files(tree):
    (tree / '.ignore').write_text('*.txt\n')
    extra = tree / 'extra'
    extra.write_text('*.py\n')

    def search():
        return Ripgrepy('needle', str(tree)).files_with_matches().sort('path')

    assert matched_files(search().run(), tree) == ['a.py']
    assert matched_files(search().ignore_file(str(extra)).run(), tree) == []
    assert matched_files(search().no_ignore().run(), tree) == ['a.py', 'b.txt', 'sub/c.txt']


def test_filename_shown_for_directory_unless_disabled(tree):
    assert Ripgrepy('needle', str(tree)).glob('*.py').run().as_string == f'{tree}/a.py:needle\n'
    assert Ripgrepy('needle', str(tree)).glob('*.py').no_filename().run().as_string == 'needle\n'


def test_type_list():
    assert 'py: ' in Ripgrepy('', '').type_list().run().as_string


def test_as_dict_and_as_json():
    out = Ripgrepy('hello', TEST_LOL).json().run()
    assert out.as_dict == [{
        'type': 'match',
        'data': {
            'path': {'text': TEST_LOL},
            'lines': {'text': 'hello\n'},
            'line_number': 2,
            'absolute_offset': 6,
            'submatches': [{'match': {'text': 'hello'}, 'start': 0, 'end': 5}],
        },
    }]
    assert isinstance(out.as_json, str)
    assert json.loads(out.as_json) == out.as_dict
    # as_string keeps every rg message, not only matches
    types = [json.loads(line)['type'] for line in out.as_string.splitlines()]
    assert types == ['begin', 'match', 'end', 'summary']


def test_json_no_match():
    out = Ripgrepy('zzz', TEST_LOL).json().run()
    assert out.as_dict == []
    assert out.as_json == '[]'


@pytest.mark.parametrize('prop', ['as_dict', 'as_json'])
def test_structured_output_requires_json(prop):
    out = Ripgrepy('lol', LOL).run()
    with pytest.raises(TypeError, match=prop):
        getattr(out, prop)


def test_output_object():
    rg = Ripgrepy('lol', LOL)
    out = rg.run()
    assert isinstance(out, RipGrepOut)
    assert repr(out) == str(out) == out.as_string
    assert out.command == rg.command


def test_invalid_regex_returns_stderr():
    assert 'regex parse error' in Ripgrepy('(', LOL).run().as_string


def test_rg_not_found():
    with pytest.raises(RipGrepNotFound):
        Ripgrepy('lol', LOL, rg_path='no-such-rg-binary')


def test_custom_rg_path():
    rg_path = shutil.which('rg')
    rg = Ripgrepy('hello', TEST_LOL, rg_path=rg_path)
    assert rg.run_rg().as_string == 'hello\n'
    assert rg.command[0] == rg_path


def test_universal_newlines(tmp_path):
    file = tmp_path / 'crlf.txt'
    file.write_bytes(b'needle\r\n')
    assert Ripgrepy('needle', str(file)).run().as_string == 'needle\n'
    raw = Ripgrepy('needle', str(file)).run(universal_newlines=False)
    assert raw.as_string == 'needle\r\n'
    error = Ripgrepy('(', str(file)).run(universal_newlines=False)
    assert 'regex parse error' in error.as_string


@pytest.mark.xfail(strict=True, reason='regexp() still sends an empty pattern, which rg reads as a path')
def test_regexp():
    assert Ripgrepy('', TEST_LOL).regexp('hello').run().as_string == 'hello\n'


@pytest.mark.xfail(strict=True, reason='file() still sends the pattern, which rg reads as a path')
def test_file(tmp_path):
    patterns = tmp_path / 'patterns'
    patterns.write_text('hello\n')
    assert Ripgrepy('', TEST_LOL).file(str(patterns)).run().as_string == 'hello\n'


@pytest.mark.xfail(strict=True, reason='files() still sends the pattern, which rg reads as a path')
def test_files(tree):
    out = Ripgrepy('', str(tree)).files().glob('*.py').run()
    assert matched_files(out, tree) == ['a.py']


@pytest.mark.xfail(strict=True, reason='run() drops stdout on exit code 1 (no match)')
def test_passthru_without_match():
    assert Ripgrepy('zzz', TEST_LOL).passthru().run().as_string != ''


@pytest.mark.xfail(strict=True, reason='run() drops matches when any file errors (exit code 2)')
def test_matches_kept_on_partial_error(tree):
    (tree / 'dangling').symlink_to(tree / 'missing')
    assert 'a.py:needle' in Ripgrepy('needle', str(tree)).follow().run().as_string


@pytest.mark.xfail(strict=True, reason='run() appends pattern and path to self.command on every call')
def test_run_twice():
    rg = Ripgrepy('hello', TEST_LOL)
    assert rg.run().as_string == rg.run().as_string


def test_nonexistent_path_returns_stderr(tmp_path):
    missing = str(tmp_path / 'missing')
    out = Ripgrepy('lol', missing).run().as_string
    assert out.startswith('rg: ') and missing in out


@pytest.mark.parametrize('name, path', [
    ('a.txt', '.'),
    ('a.txt', 'a.txt'),
    ('a.txt', '{tmp}/a.txt'),
    ('with space.txt', '{tmp}/with space.txt'),
    ('a.txt', '~/a.txt'),
    ('-f', '-f'),
], ids=['directory', 'file', 'absolute', 'space', 'tilde', 'leading_dash'])
def test_path(tmp_path, monkeypatch, name, path):
    (tmp_path / name).write_text('needle\n')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('HOME', str(tmp_path))
    out = Ripgrepy('needle', path.format(tmp=tmp_path)).no_filename().run()
    assert out.as_string == 'needle\n'


@pytest.mark.parametrize('pattern', ['-dash', '--pre=sh'])
def test_leading_dash_pattern_is_literal(pattern):
    rg = Ripgrepy(pattern, TEST_LOL)
    assert rg.run().as_string == pattern + '\n'
    assert rg.command[-3:] == ['--', pattern, TEST_LOL]


def test_pre_builder_executes(marker):
    """Positive control: the marker harness does detect execution."""
    Ripgrepy('x', str(marker.parent)).pre('sh').run()
    assert marker.exists()


@pytest.mark.parametrize('flag', FLAGS)
def test_pattern_not_parsed_as_option(marker, flag):
    out = Ripgrepy(flag, str(marker.parent)).run()
    assert not marker.exists()
    assert flag in out.as_string.split(':', 1)[1].splitlines()[0]


@pytest.mark.parametrize('flag', FLAGS)
def test_path_not_parsed_as_option(marker, flag):
    out = Ripgrepy('x', flag).run()
    assert not marker.exists()
    assert out.as_string.startswith(f'rg: {flag}: ')


@pytest.mark.parametrize('flag', FLAGS)
@pytest.mark.parametrize('method', [
    'glob', 'iglob', 'type_', 'regexp', 'replace', 'encoding', 'max_count',
    'sort', 'pre_glob',
])
def test_builder_value_not_parsed_as_option(marker, method, flag):
    getattr(Ripgrepy('x', str(marker.parent)), method)(flag).run()
    assert not marker.exists()


@pytest.mark.parametrize('pattern, path', [('--pre=sh', 'x'), ('x', '--pre=sh')],
                         ids=['pattern', 'path'])
@pytest.mark.parametrize('method, args', [
    *[pytest.param(method, args, id=method) for method, args, _ in BUILDERS],
])
def test_no_builder_defeats_separator(marker, method, args, pattern, path):
    getattr(Ripgrepy(pattern, path), method)(*args).run()
    assert not marker.exists()
