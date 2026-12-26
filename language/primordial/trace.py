# SPDX-License-Identifier: AGPL-3.0-or-later
"""Read-only, run-scoped trace of a durable journal (VAL-F-TRACE).

The store is opened with SQLite's ``mode=ro`` URI and ``query_only``; nothing here
writes a row, evaluates a program or invokes an effect. A WAL-mode store that has no
live WAL index is opened ``immutable=1`` so that no ``-wal``/``-shm`` side file is
created; when SQLite has to create one anyway the output says so. Only rows of the
named run are read, artifacts only by ids that run references. Bodies, outbox text
and reconciliation text may hold user data and are hidden unless requested; provider
receipts and unreceipted intents have environment/argv-like, host-path and
credential-like fields redacted and URL queries stripped unless requested.
See design/trace.md for the derivation of status and the limits of the journal.
"""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit, urlunsplit

from .frontend import Diagnostic
from .diagnostics import scalar_position
from .general.checker import resolve_path
from .runtime import canonical, digest, REF

GENERAL_SCHEMA = 2
LEGACY_SCHEMA = 1
# Redaction is by key name and by value shape, not by content inspection. A key is compared after
# normalization (camelCase split, lower case, '-', '.' and whitespace to '_', edge '_' stripped): the whole key
# against REDACTED_KEYS (which names the vendor API-key header spellings), each '_'-separated part against
# REDACTED_PARTS (key, token, secret, authorization, cookie, password, bearer, auth, ...) and the key with
# separators removed against COMPOUND_WORDS (apikey, accesstoken, ...), all case-insensitively. Host
# environment/argv/path carriers (the foreign endpoint descriptor's argv, files and path_bindings hold absolute
# host paths) and credential carriers are hidden; VISIBLE_KEYS lists the one documented exception,
# idempotency_key, the runtime's own digest of run, address and identity. Credential names that hold none of
# the generic words (passphrase, jwt, assertion, otp) are listed outright. Every URL inside a string value,
# whole or embedded in free text, loses its userinfo, query and fragment; a dict key that is itself URL-shaped
# is stripped the same way before it is printed or named in redacted_fields. Secrets embedded in free text
# under an innocent key and not URL-shaped are not detected; --show-receipts is the full view. See design/trace.md.
REDACTED_KEYS = {'env', 'environ', 'environment', 'argv', 'args', 'arguments', 'command', 'cmd', 'cwd',
                 'path', 'home', 'token', 'secret', 'api_key', 'apikey', 'x_api_key', 'authorization',
                 'proxy_authorization', 'password', 'passwd', 'pwd', 'credentials', 'credential',
                 'session_id', 'sessionid', 'session', 'cookie', 'cookies', 'set_cookie', 'bearer', 'auth',
                 'oauth', 'files', 'dependencies', 'path_bindings', 'private_key', 'secret_key',
                 'client_secret', 'access_token', 'refresh_token', 'id_token',
                 'x_goog_api_key', 'ocp_apim_subscription_key', 'anthropic_api_key', 'openai_api_key',  # paid-api-gate:doc-ref
                 'x_auth_token', 'x_amz_security_token', 'subscription_key', 'signature', 'pin',
                 'passphrase', 'jwt', 'assertion', 'otp'}
REDACTED_PARTS = {'env', 'environ', 'argv', 'cwd', 'home', 'path', 'token', 'secret', 'secrets', 'password',
                  'passwd', 'credential', 'credentials', 'cookie', 'cookies', 'auth', 'authorization',
                  'authentication', 'oauth', 'bearer', 'apikey', 'key', 'keys', 'signature', 'passphrase', 'jwt',
                  'assertion', 'otp'}
COMPOUND_WORDS = ('apikey', 'accesstoken', 'authtoken', 'sessiontoken', 'securitytoken', 'idtoken', 'refreshtoken',
                  'secretkey', 'privatekey', 'subscriptionkey', 'clientsecret', 'setcookie', 'passphrase')
VISIBLE_KEYS = {'idempotency_key'}
URL_ANY = re.compile(r'[A-Za-z][A-Za-z0-9+.\-]*://[^\s"\'<>]+')
WAL_FORMAT = 2  # header bytes 18/19 (write/read version) are 2 for a WAL-mode database file
NO_DIAGNOSTIC = ('The journal records no diagnostic: a run that stopped on a host diagnostic or an '
                 'interrupted process keeps its committed calls and a NULL result only. The diagnostic '
                 'code, message and position were printed by the CLI that ran it and are not recoverable here.')


# ---------------------------------------------------------------- read-only access

def side_files(path):
    """The files SQLite may keep next to a database, by suffix."""
    return {suffix: path.parent / (path.name + suffix) for suffix in ('-wal', '-shm', '-journal')}


def journal_kind(path):
    """'wal', 'rollback' or 'unknown' from the file header alone; nothing is opened through SQLite."""
    with path.open('rb') as handle:
        header = handle.read(100)
    if len(header) < 100 or not header.startswith(b'SQLite format 3\x00'):
        return 'unknown'
    return 'wal' if header[18] == WAL_FORMAT and header[19] == WAL_FORMAT else 'rollback'


def no_live_wal_index(path):
    """True for a WAL-mode store (header bytes 18/19) with no -shm and no or an empty -wal: no connection
    is open on it, so an immutable=1 read is consistent and creates no side file. Shared with the general
    runtime's read-only openers (run_exists, inspect_general), which otherwise fail on a system SQLite that
    refuses a plain read-only open of such a store (durable_policy_revalidation_r2 W1)."""
    path = Path(path)
    if not path.is_file() or journal_kind(path) != 'wal':
        return False
    files = side_files(path)
    wal_empty = not files['-wal'].exists() or files['-wal'].stat().st_size == 0
    return not files['-shm'].exists() and wal_empty


def open_read_only(path):
    """Open the store for reading without creating files.

    Rollback-journal stores open with mode=ro, which creates nothing. A WAL-mode store needs a WAL index
    (-shm) to be read under locks; when none exists and the -wal file is absent or empty no connection
    is open on the store, so it is opened immutable=1 (no side files, no locks) and the caller reports
    that mode. When the -wal holds frames, mode=ro is the only consistent read: in a writable directory
    SQLite creates the index (reported by the caller), in a read-only one this refuses with E_HOST_IO.
    Returns the connection and an access record with the mode and which side files existed before.
    """
    path = Path(path)
    if not path.is_file():
        raise Diagnostic('E_HOST_IO', 'Store does not exist: ' + str(path))
    kind = journal_kind(path)
    files = side_files(path)
    present = {suffix: file.exists() for suffix, file in files.items()}
    immutable = no_live_wal_index(path)
    uri = resolve_path(path).as_uri() + '?mode=ro' + ('&immutable=1' if immutable else '')
    db = sqlite3.connect(uri, uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA query_only=1')
        db.execute('BEGIN')
        db.execute('SELECT count(*) FROM sqlite_master').fetchone()
    except sqlite3.OperationalError as exc:
        db.close()
        if kind == 'wal' and ('readonly' in str(exc) or 'unable to open' in str(exc)):
            raise Diagnostic('E_HOST_IO', 'WAL-mode store ' + str(path) + ' has uncheckpointed frames in its -wal file and '
                             'no WAL index can be created in its directory; a consistent read needs the -shm index (SQLite: '
                             + str(exc) + '). Checkpoint the store or copy it together with its -wal file to a writable directory.') from exc
        raise
    return db, {'mode': 'ro-immutable' if immutable else 'ro', 'journal': kind, 'present': present}


def created_side_files(path, access):
    path = Path(path)
    return sorted(file.name for suffix, file in side_files(path).items() if not access['present'][suffix] and file.exists())


def load_json(text, what, expect=None):
    """Parse a journal column; a wrong JSON type (a tampered row holding "s" or []) is as malformed as bad JSON."""
    try:
        value = json.loads(text)
    except (ValueError, TypeError) as exc:
        raise Diagnostic('E_JOURNAL', 'Malformed ' + what) from exc
    if expect is not None and not isinstance(value, expect):
        raise Diagnostic('E_JOURNAL', 'Malformed ' + what + ': expected a JSON ' + ('object' if expect is dict else expect.__name__))
    return value


def require_text(what, rows, columns, nullable=()):
    """Every journal column the trace parses, prints, hashes or sorts must hold text. SQLite's TEXT affinity
    coerces numbers to text but keeps a BLOB in any column, NOT NULL included, and a column inside a composite
    key may hold NULL; either value would reach a format, a comparison, a digest or JSON serialization as
    bytes/None and surface as a traceback. A tampered row is as malformed as bad JSON and is refused here,
    before anything is built from it. ``nullable`` names the columns the runtime itself leaves NULL."""
    for item in rows:
        for column in columns:
            value = item[column]
            if not isinstance(value, str) and not (value is None and column in nullable):
                raise Diagnostic('E_JOURNAL', 'Malformed ' + what + ': ' + column + ' is not text')


def require_step(what, rows):
    """The legacy step columns are INTEGER, but SQLite's INTEGER affinity keeps non-numeric text, a REAL and any
    BLOB, and nothing bounds the sign. The value orders the calls, keys the effect map and indexes
    ``program.steps``; anything but a non-negative int reaches a comparison or a tuple index as str/bytes/float
    and raises, and a negative one silently names the wrong declared step. Refused here like a non-text column."""
    for item in rows:
        value = item['step']
        if not isinstance(value, int) or value < 0:
            raise Diagnostic('E_JOURNAL', 'Malformed ' + what + ': step is not a non-negative integer')


# ---------------------------------------------------------------- summaries

def text_summary(text, show):
    item = {'kind': 'text', 'chars': len(text), 'bytes': len(text.encode('utf-8')), 'sha256': digest(text)}
    if show:
        item['text'] = text
    return item


def summarize(value, show=False, depth=0):
    """Describe a journaled value without printing text, unless show is set."""
    if depth > 64:
        return {'kind': 'nested', 'note': 'depth limit'}
    if value is None:
        return {'kind': 'unit'}
    if isinstance(value, bool) or isinstance(value, int):
        return {'kind': 'bool' if isinstance(value, bool) else 'i64', 'value': value}
    if isinstance(value, str):
        return text_summary(value, show)
    if isinstance(value, list):
        return {'kind': 'list', 'len': len(value)}
    if isinstance(value, dict):
        if set(value) == {'$opaque', 'id'}:
            return {'kind': 'opaque', 'type': value['$opaque'], 'id': value['id']}
        if set(value) == {'$type', 'tag', 'values'} and isinstance(value['values'], list):
            payloads = []
            for item in value['values']:
                # An Err reason is the program's own diagnostic text; show it as such.
                if value['tag'] == 'Err' and isinstance(item, str) and len(item) <= 256:
                    payloads.append({'kind': 'reason', 'text': item})
                else:
                    payloads.append(summarize(item, show, depth + 1))
            return {'kind': 'variant', 'type': value['$type'], 'tag': value['tag'], 'values': payloads}
        if set(value) == {'$type', 'fields'} and isinstance(value['fields'], dict):
            return {'kind': 'record', 'type': value['$type'],
                    'fields': {k: summarize(v, show, depth + 1) for k, v in value['fields'].items()}}
        return {'kind': 'object', 'keys': sorted(map(str, value))}
    return {'kind': type(value).__name__}


def referenced_artifacts(value, found, depth=0):
    if depth > 64:
        return
    if isinstance(value, dict):
        if value.get('$opaque') in {'Artifact<Text>', 'Recovery<Text>'} and isinstance(value.get('id'), str):
            found.add(value['id'])
        for item in value.values():
            referenced_artifacts(item, found, depth + 1)
    elif isinstance(value, list):
        for item in value:
            referenced_artifacts(item, found, depth + 1)
    elif isinstance(value, str) and REF.fullmatch(value):
        found.add(value)


def normalize_key(key):
    key = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', '_', str(key))
    return re.sub(r'[\s.\-]+', '_', key.lower()).strip('_')


def sensitive_key(key):
    norm = normalize_key(key)
    if norm in VISIBLE_KEYS:
        return False
    squashed = norm.replace('_', '')
    return (norm in REDACTED_KEYS or any(part in REDACTED_PARTS for part in norm.split('_') if part)
            or any(word in squashed for word in COMPOUND_WORDS))


def strip_url(url):
    """One URL without its userinfo, query and fragment; None when there was nothing to strip."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return '$redacted'
    userinfo = '@' in parts.netloc
    if not (userinfo or parts.query or parts.fragment):
        return None
    netloc = '$redacted@' + parts.netloc.rsplit('@', 1)[1] if userinfo else parts.netloc
    return urlunsplit((parts.scheme, netloc, parts.path, '', '')) + ('?$redacted' if parts.query or parts.fragment else '')


def redact_url(text):
    """The string with every URL in it (whole or embedded in free text) stripped of userinfo, query and fragment;
    None when there was nothing to strip. A whole-string URL that cannot be parsed becomes {"$redacted": "url"}."""
    changed = False

    def replace(match):
        nonlocal changed
        stripped = strip_url(match.group(0))
        if stripped is None:
            return match.group(0)
        changed = True
        return stripped
    result = URL_ANY.sub(replace, text)
    if not changed:
        return None
    return {'$redacted': 'url'} if result == '$redacted' else result


def redact(value, removed, label='', depth=0):
    """Hide environment/argv-like, host-path and credential-like fields; strip URL queries. `removed` collects
    the keys hidden (``key``) and the URL-bearing keys stripped (``key:query``)."""
    if depth > 64:
        removed.append((label or 'value') + ':depth')
        return {'$redacted': 'depth'}
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            shown = str(key)
            stripped = redact_url(shown)
            if stripped is not None:
                # A key can carry a URL with a query (`https://h/?token=…: value`); the key itself is stripped
                # before it is printed anywhere, including the redacted_fields list and the $redacted marker.
                shown = stripped if isinstance(stripped, str) else '$redacted'
                while shown in result or shown in value:
                    shown += '#'
                removed.append(shown + ':key')
            if sensitive_key(key):
                removed.append(shown)
                result[shown] = {'$redacted': shown}
            else:
                result[shown] = redact(item, removed, shown, depth + 1)
        return result
    if isinstance(value, list):
        return [redact(item, removed, label, depth + 1) for item in value]
    if isinstance(value, str):
        stripped = redact_url(value)
        if stripped is not None:
            removed.append((label or 'value') + ':query')
            return stripped
    return value


def describe_artifact(db, ref, show):
    row = db.execute('SELECT body FROM artifacts WHERE id=?', (ref,)).fetchone()
    item = {'id': ref}
    if row is None:
        item.update(integrity='missing')
        return item
    if not isinstance(row['body'], str):
        # A BLOB in the NOT NULL TEXT column, or a NULL written past the constraint by a schema rewrite
        # (tooling_hardening_revalidation_r3 B4): not a journal row of this run, so a verdict rather than E_JOURNAL.
        item.update(integrity='not-text', bytes=0 if row['body'] is None else len(row['body']))
        return item
    try:
        body = json.loads(row['body'])
    except (ValueError, TypeError):
        item.update(integrity='invalid-json', bytes=len(row['body'].encode('utf-8')))
        return item
    envelope = (isinstance(body, dict) and set(body) == {'text', 'sources'} and isinstance(body['text'], str)
                and isinstance(body['sources'], list) and all(isinstance(x, str) for x in body['sources']))
    if not envelope:
        item.update(integrity='invalid-envelope')
        return item
    item.update(bytes=len(body['text'].encode('utf-8')), chars=len(body['text']), text_sha256=digest(body['text']),
                sources=list(body['sources']),
                integrity='ok' if 'sha256:' + digest(canonical(body)) == ref else 'hash-mismatch')
    if show:
        item['text'] = body['text']
    return item


# ---------------------------------------------------------------- address mapping

def parse_address(address):
    """Split 'entry:m::f/m:offset:n/.../child' into frames; None when not of that shape."""
    parts = address.split('/')
    if not parts or not parts[0].startswith('entry:'):
        return None
    frames, child = [], False
    for segment in parts[1:]:
        if segment == 'child':
            child = True
            continue
        pieces = segment.rsplit(':', 2)
        if len(pieces) != 3 or not pieces[1].isdigit() or not pieces[2].isdigit():
            return None
        frames.append({'module': pieces[0], 'offset': int(pieces[1]), 'occurrence': int(pieces[2])})
    return {'entry': parts[0][len('entry:'):], 'frames': frames, 'child': child}


def locate(program, module, offset):
    source = program.modules[module].source if module in program.modules else None
    if source is None or offset > len(source):
        return None
    position = scalar_position(source, offset)
    lines = source.split('\n')
    return {'module': module, 'line': position['line'], 'column': position['column'],
            'text': lines[position['line'] - 1].strip() if position['line'] <= len(lines) else ''}


def map_general_address(program, address):
    parsed = parse_address(address)
    if parsed is None or not parsed['frames']:
        return None
    stack = [locate(program, f['module'], f['offset']) for f in parsed['frames']]
    if any(x is None for x in stack):
        return None
    site = dict(stack[-1])
    site['stack'] = stack[:-1]
    if parsed['child']:
        site['child'] = True
    return site


def load_general_source(source, root):
    from .general import load
    from .general_runtime import runtime_intrinsics
    return load(Path(source), root=root, intrinsics=runtime_intrinsics())


# ---------------------------------------------------------------- schema 2

def trace_general(db, run_id, *, show_bodies, show_receipts, source, root):
    row = db.execute('SELECT * FROM g_runs WHERE id=?', (run_id,)).fetchone()
    if row is None:
        raise Diagnostic('E_RUN_MISSING', 'No general run ' + run_id)
    events = [dict(x) for x in db.execute('SELECT rowid AS seq, address, op, input_hash, result FROM g_events WHERE run=? ORDER BY rowid', (run_id,))]
    intents = [dict(x) for x in db.execute('SELECT rowid AS seq, address, identity FROM g_intents WHERE run=? ORDER BY rowid', (run_id,))]
    receipts = [dict(x) for x in db.execute('SELECT address, body FROM g_provider_receipts WHERE run=? ORDER BY rowid', (run_id,))]
    reconciliations = [dict(x) for x in db.execute('SELECT receipt_id, address, evidence FROM g_reconciliations WHERE run=? ORDER BY rowid', (run_id,))]
    outbox = [dict(x) for x in db.execute('SELECT address, artifact, text FROM g_outbox WHERE run=? ORDER BY rowid', (run_id,))]
    children = [dict(x) for x in db.execute('SELECT id, source, state FROM g_children WHERE run=? ORDER BY rowid', (run_id,))]
    # Every column read above is checked to be text before anything is parsed, printed, hashed or sorted: a SQL
    # NULL in a composite-key column or a BLOB in any column (NOT NULL does not refuse one) is E_JOURNAL, not a
    # TypeError somewhere downstream. g_runs.result is the one column the runtime itself leaves NULL.
    require_text('run', (row,), ('identity', 'result'), nullable=('result',))
    require_text('general receipt', events, ('address', 'op', 'input_hash', 'result'))
    require_text('intent', intents, ('address', 'identity'))
    require_text('provider receipt', receipts, ('address', 'body'))
    require_text('reconciliation', reconciliations, ('receipt_id', 'address', 'evidence'))
    require_text('outbox entry', outbox, ('address', 'artifact', 'text'))
    require_text('child', children, ('id', 'source', 'state'))
    identity = load_json(row['identity'], 'run identity', dict)
    result = None if row['result'] is None else load_json(row['result'], 'run result')

    program, source_info = None, {'status': 'not-provided'}
    if source is not None:
        program = load_general_source(source, root)
        if program.closure_hash == identity.get('closure_hash'):
            source_info = {'status': 'matched', 'closure_hash': program.closure_hash, 'entry_module': program.entry_module,
                           'modules': sorted(program.modules)}
        else:
            source_info = {'status': 'mismatch', 'message': 'source does not match this run',
                           'source_closure_hash': program.closure_hash, 'run_closure_hash': identity.get('closure_hash')}
            program = None

    # reconcile() completes an intent by inserting a g_reconciliations row and a derive event at the same
    # address; the call is then journaled but was adjudicated, not observed, and the trace says which.
    reconciled = {}
    for item in reconciliations:
        evidence = load_json(item['evidence'], 'reconciliation evidence ' + item['receipt_id'])
        reconciled[item['address']] = {'receipt_id': item['receipt_id'],
                                       'authority_kind': evidence.get('authority_kind') if isinstance(evidence, dict) else None,
                                       'provider_verified': evidence.get('provider_verified') if isinstance(evidence, dict) else None}

    refs = set()
    calls = []
    completed = set()
    for index, event in enumerate(events):
        value = load_json(event['result'], 'general receipt at ' + event['address'])
        referenced_artifacts(value, refs)
        call = {'index': index, 'state': 'complete', 'op': event['op'], 'address': event['address'],
                'input_hash': event['input_hash'], 'result': summarize(value, show_bodies)}
        if event['address'] in reconciled:
            call['reconciliation'] = reconciled[event['address']]
        if program is not None:
            call['source'] = map_general_address(program, event['address'])
        calls.append(call)
        completed.add(event['address'])
    uncertain = []
    for intent in intents:
        if intent['address'] in completed or '/retry/' in intent['address']:
            continue
        body = load_json(intent['identity'], 'intent identity at ' + intent['address'], dict)
        if isinstance(body.get('source'), str):
            refs.add(body['source'])
        call = {'index': len(calls), 'state': 'UNCERTAIN', 'address': intent['address'],
                'op': body.get('operation', 'derive') if body.get('kind') == 'foreign' else 'derive',
                'input_hash': body.get('input_hash'), 'result': None,
                'note': 'intent recorded, no receipt committed; a model call is retried on the next run, a foreign call is not; reconcile to supply an observed receipt'}
        # The intent is the one place an uncertain run shows its endpoint: a foreign descriptor carries the
        # host argv, interpreter and dependency paths, so it is redacted exactly like a provider receipt.
        intent_view = {k: body[k] for k in ('kind', 'role', 'adapter', 'idempotency_key', 'endpoint') if k in body}
        if show_receipts:
            call['intent'] = intent_view
        else:
            removed = []
            call['intent'] = redact(intent_view, removed)
            call['intent_redacted_fields'] = sorted(set(removed))
        if program is not None:
            call['source'] = map_general_address(program, intent['address'])
        calls.append(call)
        uncertain.append(intent['address'])
    referenced_artifacts(result, refs)
    for entry in outbox:
        refs.add(entry['artifact'])
    for child in children:
        if REF.fullmatch(child['source']):
            refs.add(child['source'])
        elif child['source'].startswith('{'):
            try:
                referenced_artifacts(json.loads(child['source']), refs)
            except (ValueError, TypeError):
                pass

    outcome = None
    if result is not None:
        outcome = 'value'
        if isinstance(result, dict) and isinstance(result.get('$type'), str) and result['$type'].startswith('Outcome<') and result.get('tag') in {'Ok', 'Err'}:
            outcome = 'ok' if result['tag'] == 'Ok' else 'error'
    if result is not None:
        status, reason = 'complete', 'g_runs.result is recorded' + (' and the Outcome is Err' if outcome == 'error' else '')
        if uncertain:
            reason += '; an intent without receipt remains (listed as UNCERTAIN)'
    elif uncertain:
        status, reason = 'uncertain', str(len(uncertain)) + ' intent(s) have no receipt; the run cannot continue until reconciled'
    elif events and events[-1]['address'] in reconciled:
        last = reconciled[events[-1]['address']]
        status, reason = 'reconciled', ('no result recorded and the last journaled call was completed by an explicit reconciliation ('
                                        + str(last['authority_kind']) + ', provider_verified ' + json.dumps(last['provider_verified'])
                                        + '), not observed by the run; the run awaits resume. A resumed run that failed before its next call looks the same')
    elif events and events[-1]['op'] == 'checkpoint':
        status, reason = 'paused', 'no result recorded and the last journaled call is a checkpoint; a resumed run that failed before its next call looks the same'
    else:
        status, reason = 'error', ('no result, no pending intent and ' + ('no journaled call' if not events else 'the last journaled call is not a checkpoint') + '; ' + NO_DIAGNOSTIC)

    inputs = identity.get('inputs')
    identity_view = {k: identity[k] for k in ('semantics', 'closure_hash', 'entry', 'adapter', 'foreign_registry') if k in identity}
    identity_view['inputs'] = {'keys': sorted(inputs) if isinstance(inputs, dict) else None, 'sha256': digest(canonical(inputs))}
    if show_bodies:
        identity_view['inputs']['value'] = inputs

    receipt_views = []
    for receipt in receipts:
        body = load_json(receipt['body'], 'provider receipt at ' + receipt['address'])
        removed = []
        view = {'address': receipt['address'], 'sha256': digest(canonical(body))}
        if show_receipts:
            view['body'] = body
        else:
            view['body'] = redact(body, removed)
            view['redacted_fields'] = sorted(set(removed))
        receipt_views.append(view)
    reconciliation_views = []
    for item in reconciliations:
        evidence = load_json(item['evidence'], 'reconciliation evidence ' + item['receipt_id'])
        receipt = evidence.get('receipt') if isinstance(evidence, dict) else None
        view = {'receipt_id': item['receipt_id'], 'address': item['address'],
                'authority_kind': evidence.get('authority_kind') if isinstance(evidence, dict) else None,
                'authority': evidence.get('authority') if isinstance(evidence, dict) else None,
                'provider_verified': evidence.get('provider_verified') if isinstance(evidence, dict) else None}
        if isinstance(receipt, dict):
            if isinstance(receipt.get('text'), str):
                view['text'] = text_summary(receipt['text'], show_bodies)
            intent = receipt.get('intent')
            if isinstance(intent, dict) and isinstance(intent.get('source'), str):
                refs.add(intent['source'])
                view['intent_source'] = intent['source']
        reconciliation_views.append(view)

    return {
        'status': status, 'status_reason': reason, 'outcome': outcome,
        'run': {'id': run_id, 'identity': identity_view,
                'result': None if result is None else summarize(result, show_bodies)},
        'calls': calls, 'uncertain': uncertain,
        'artifacts': [describe_artifact(db, ref, show_bodies) for ref in sorted(refs)],
        'outbox': [{'address': e['address'], 'artifact': e['artifact'], **text_summary(e['text'], show_bodies)} for e in outbox],
        'children': children,
        'provider_receipts': receipt_views,
        'reconciliations': reconciliation_views,
        'source': source_info,
    }


# ---------------------------------------------------------------- schema 1

def trace_legacy(db, run_id, *, show_bodies, source):
    run = db.execute('SELECT * FROM runs WHERE id=?', (run_id,)).fetchone()
    if run is None:
        raise Diagnostic('E_RUN_MISSING', 'No legacy run ' + run_id)
    steps = [dict(x) for x in db.execute('SELECT step, result FROM steps WHERE run=? ORDER BY step', (run_id,))]
    effect_rows = [dict(x) for x in db.execute('SELECT step, state FROM effects WHERE run=?', (run_id,))]
    outbox = [dict(x) for x in db.execute('SELECT step, artifact, text FROM outbox WHERE run=? ORDER BY step', (run_id,))]
    # Same rule as trace_general: every column read is checked before anything is built from it. A TEXT column may
    # hold a BLOB, an INTEGER column may hold text, a REAL or a BLOB, and a CHECK constraint holds only while nobody
    # writes past it (PRAGMA ignore_check_constraints), so effects.state is checked against the two states the
    # runtime writes rather than trusted to its constraint.
    require_text('run', (run,), ('source_hash', 'version', 'adapter'))
    require_step('step receipt', steps)
    require_text('step receipt', steps, ('result',))
    require_step('effect', effect_rows)
    require_text('effect', effect_rows, ('state',))
    for item in effect_rows:
        if item['state'] not in ('pending', 'complete'):
            raise Diagnostic('E_JOURNAL', 'Malformed effect: state is not pending or complete')
    require_step('outbox entry', outbox)
    require_text('outbox entry', outbox, ('artifact', 'text'))
    effects = {x['step']: x['state'] for x in effect_rows}

    program, source_info = None, {'status': 'not-provided'}
    if source is not None:
        from .frontend import check, MAX_SOURCE_BYTES
        from .general import lex
        raw = Path(source).read_bytes()
        if len(raw) > MAX_SOURCE_BYTES:
            raise Diagnostic('E_LIMIT', 'Source exceeds 1 MiB')
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError as exc:
            raise Diagnostic('E_ENCODING', 'Source must be valid UTF-8') from exc
        if lex(text)[0].value == 'module':
            source_info = {'status': 'mismatch', 'message': 'source does not match this run',
                           'detail': 'a general module program cannot be the source of a v0.1 workflow run'}
        else:
            program = check(text)
            if program.source_hash == run['source_hash']:
                source_info = {'status': 'matched', 'source_hash': program.source_hash, 'task': program.name,
                               'total_steps': len(program.steps)}
            else:
                source_info = {'status': 'mismatch', 'message': 'source does not match this run',
                               'source_hash': program.source_hash, 'run_source_hash': run['source_hash']}
                program = None
    lines = text.split('\n') if program is not None else []
    if program is not None and steps and (len(steps) > len(program.steps) or max(step['step'] for step in steps) >= len(program.steps)):
        # The per-row rule bounds a step below at 0; the matched program bounds it above and bounds the count
        # (tooling_hardening_revalidation_r3 B3, O11): a receipt the program cannot place is a malformed journal.
        raise Diagnostic('E_JOURNAL', 'Malformed step receipts: ' + str(len(steps)) + ' receipt(s) with steps up to '
                         + str(max(step['step'] for step in steps)) + ' for ' + str(len(program.steps)) + ' declared step(s)')

    def site(index):
        declared = program.steps[index]
        return {'line': declared.token.line, 'column': declared.token.column,
                'text': lines[declared.token.line - 1].strip() if declared.token.line <= len(lines) else ''}

    refs, calls, done = set(), [], set()
    for step in steps:
        value = load_json(step['result'], 'step receipt ' + str(step['step']))
        referenced_artifacts(value, refs)
        kind, data = (value.get('type'), value.get('data')) if isinstance(value, dict) else (None, value)
        handle = kind in {'Artifact<Text>', 'Recovery<Text>'} and isinstance(data, str)
        call = {'index': step['step'], 'state': 'complete', 'result_type': kind,
                'result': {'kind': 'opaque', 'type': kind, 'id': data} if handle else summarize(data, show_bodies)}
        if step['step'] in effects:
            call['effect'] = effects[step['step']]
        if program is not None and step['step'] < len(program.steps):
            call['op'] = program.steps[step['step']].op
            call['source'] = site(step['step'])
        calls.append(call)
        done.add(step['step'])
    uncertain = []
    for index in sorted(effects):
        if index in done or effects[index] != 'pending':
            continue
        call = {'index': index, 'state': 'UNCERTAIN', 'op': 'derive', 'effect': 'pending', 'result': None,
                'note': 'model-call intent recorded, no receipt committed; retried on the next run unless reconciled first'}
        if program is not None and index < len(program.steps):
            call['source'] = site(index)
        calls.append(call)
        uncertain.append(index)
    for entry in outbox:
        refs.add(entry['artifact'])
    calls.sort(key=lambda c: c['index'])

    if uncertain:
        status, reason = 'uncertain', str(len(uncertain)) + ' pending model-call effect(s) without a step receipt'
    elif program is not None:
        if steps and len(steps) == len(program.steps) and program.steps[-1].op == 'return':
            status, reason = 'complete', 'every declared step has a receipt and the last is return'
        elif steps and program.steps[len(steps) - 1].op == 'checkpoint':
            status, reason = 'paused', 'the last receipted step is a checkpoint'
        else:
            status, reason = 'error', 'receipts stop before the declared return and not at a checkpoint; ' + NO_DIAGNOSTIC
    elif calls and calls[-1].get('result_type') == 'Unit':
        status, reason = 'paused', 'the last receipted step returned Unit, which only checkpoint does'
    else:
        status, reason = 'undetermined', 'legacy journals record no run result; pass --source to distinguish complete from interrupted'

    return {
        'status': status, 'status_reason': reason, 'outcome': None,
        'run': {'id': run_id, 'identity': {'semantics': run['version'], 'source_hash': run['source_hash'], 'adapter': run['adapter']}, 'result': None},
        'calls': calls, 'uncertain': uncertain,
        'artifacts': [describe_artifact(db, ref, show_bodies) for ref in sorted(refs)],
        'outbox': [{'step': e['step'], 'artifact': e['artifact'], **text_summary(e['text'], show_bodies)} for e in outbox],
        'children': [], 'provider_receipts': [], 'reconciliations': [],
        'source': source_info,
    }


# ---------------------------------------------------------------- entry point

def trace(store, run_id, *, source=None, root=None, show_bodies=False, show_receipts=False):
    store = Path(store)
    db, access = open_read_only(store)
    try:
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version == GENERAL_SCHEMA:
            result = trace_general(db, run_id, show_bodies=show_bodies, show_receipts=show_receipts, source=source, root=root)
            fmt = 'primordial-general-2'
        elif version == LEGACY_SCHEMA:
            result = trace_legacy(db, run_id, show_bodies=show_bodies, source=source)
            fmt = 'primordial-core-1'
        else:
            raise Diagnostic('E_STORE_SCHEMA', 'Unknown store schema (user_version ' + str(version) + ')')
    finally:
        db.close()
    created = created_side_files(store, access)
    result['store'] = {'path': str(store), 'schema': version, 'format': fmt, 'mode': access['mode'], 'journal': access['journal'],
                       'file_sha256': hashlib.sha256(store.read_bytes()).hexdigest()}
    if created:
        result['store']['side_files_created'] = created
    result['visibility'] = {'bodies': 'shown' if show_bodies else 'hidden (artifact, outbox and reconciliation text and run inputs may hold user data; pass --show-bodies)',
                            'receipts': 'shown' if show_receipts else 'environment/argv-like, host-path and credential-like fields of provider receipts and unreceipted intents redacted, URL queries stripped (pass --show-receipts)'}
    result['notes'] = [NO_DIAGNOSTIC,
                       'This trace read one run with a read-only connection; it replayed nothing and wrote no row.']
    if access['mode'] == 'ro-immutable':
        result['notes'].append('WAL-mode store with no live WAL index: opened immutable=1 so that no -wal/-shm side file was created; '
                               'no lock was taken, so a writer that opened the store during this read would not have been noticed.')
    if created:
        result['notes'].append('SQLite created WAL side files next to the store to read it under locks: ' + ', '.join(created) +
                               '. They carry no journal content of this trace; the store file bytes are reported by file_sha256.')
    return result


def render_text(t):
    out = []
    store = t['store']
    out.append(f"run {t['run']['id']}  store {store['path']}  (schema {store['schema']}, {store['format']}, mode={store['mode']}, sha256 {store['file_sha256'][:16]}…)")
    status = t['status'] + (f" ({t['outcome']})" if t.get('outcome') else '')
    out.append(f"status: {status} — {t['status_reason']}")
    identity = t['run']['identity']
    out.append('identity: ' + '  '.join(f'{k}={shorten(v)}' for k, v in identity.items() if k != 'inputs'))
    if 'inputs' in identity:
        inputs = identity['inputs']
        out.append(f"inputs: keys={inputs.get('keys')} sha256={inputs['sha256'][:16]}…" + (f" value={json.dumps(inputs['value'], ensure_ascii=True)}" if 'value' in inputs else ''))
    if t['run']['result'] is not None:
        out.append('result: ' + describe(t['run']['result']))
    out.append(f"calls ({len(t['calls']) - len(t['uncertain'])} journaled, {len(t['uncertain'])} uncertain):")
    for call in t['calls']:
        marker = 'UNCERTAIN ' if call['state'] == 'UNCERTAIN' else ''
        where = call.get('address', f"step {call['index']}")
        line = f"  {call['index']:>3}  {marker}{call.get('op') or call.get('result_type') or '?':<16} {where}"
        if call.get('input_hash'):
            line += f"  in={call['input_hash'][:12]}…"
        if call['state'] == 'UNCERTAIN':
            intent = call.get('intent') or {}
            endpoint = intent.get('endpoint') if isinstance(intent.get('endpoint'), dict) else None
            if endpoint:
                line += f"  endpoint={endpoint.get('name')}/{endpoint.get('transport')}"
            elif intent.get('adapter'):
                line += f"  adapter={intent['adapter']}"
            line += '  ' + call['note']
        else:
            line += '  -> ' + describe(call['result'])
        if call.get('effect'):
            line += f"  effect={call['effect']}"
        if call.get('reconciliation'):
            line += f"  reconciled={call['reconciliation']['receipt_id']}"
        out.append(line)
        site = call.get('source')
        if site:
            place = f"{site.get('module', '')}:{site['line']}:{site['column']}".lstrip(':')
            out.append(f"        {place}  {site.get('text', '')}" + ('  [child]' if site.get('child') else ''))
            for frame in site.get('stack', []):
                out.append(f"        called from {frame['module']}:{frame['line']}:{frame['column']}  {frame['text']}")
    out.append(f"artifacts ({len(t['artifacts'])} referenced; {t['visibility']['bodies']}):")
    for a in t['artifacts']:
        line = f"  {a['id']}  integrity={a['integrity']}"
        if 'bytes' in a:
            line += f"  bytes={a['bytes']}  sources={len(a.get('sources', []))}"
        if 'text' in a:
            line += '  text=' + json.dumps(a['text'], ensure_ascii=True)
        out.append(line)
    out.append(f"outbox ({len(t['outbox'])}):")
    for e in t['outbox']:
        where = e.get('address', f"step {e.get('step')}")
        out.append(f"  {where}  artifact={e['artifact']}  bytes={e['bytes']}  sha256={e['sha256'][:16]}…" + ('  text=' + json.dumps(e['text'], ensure_ascii=True) if 'text' in e else ''))
    out.append(f"children ({len(t['children'])}):")
    for c in t['children']:
        out.append(f"  {c['id']}  source={c['source']}  state={c['state']}")
    out.append(f"provider receipts ({len(t['provider_receipts'])}; {t['visibility']['receipts']}):")
    for r in t['provider_receipts']:
        out.append(f"  {r['address']}  sha256={r['sha256'][:16]}…  body={json.dumps(r['body'], ensure_ascii=True, sort_keys=True)}" + (f"  redacted={r['redacted_fields']}" if r.get('redacted_fields') else ''))
    if t['reconciliations']:
        out.append(f"reconciliations ({len(t['reconciliations'])}):")
        for r in t['reconciliations']:
            out.append(f"  {r['receipt_id']}  {r['address']}  authority={r['authority_kind']}/{r['authority']}  provider_verified={r['provider_verified']}")
    src = t['source']
    if src['status'] == 'matched':
        out.append('source: matched ' + shorten(src.get('closure_hash') or src.get('source_hash')))
    elif src['status'] == 'mismatch':
        out.append('source: ' + src['message'] + ' — no mapping given')
    else:
        out.append('source: not provided (pass --source FILE [--root R] to map addresses)')
    for note in t['notes']:
        out.append('note: ' + note)
    return '\n'.join(out)


def shorten(value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=True)
    return text if len(text) <= 24 else text[:16] + '…'


def describe(summary):
    if summary is None:
        return 'none'
    kind = summary.get('kind')
    if kind == 'text':
        return f"Text(chars={summary['chars']}, sha256={summary['sha256'][:12]}…)" + ('=' + json.dumps(summary['text'], ensure_ascii=True) if 'text' in summary else '')
    if kind in {'i64', 'bool'}:
        return f"{kind.upper() if kind == 'i64' else 'Bool'} {json.dumps(summary['value'])}"
    if kind == 'unit':
        return 'Unit'
    if kind == 'list':
        return f"List(len={summary['len']})"
    if kind == 'opaque':
        return f"{summary['type']} {summary['id']}"
    if kind == 'variant':
        return f"{summary['type']}::{summary['tag']}(" + ', '.join(describe(v) for v in summary['values']) + ')'
    if kind == 'reason':
        return json.dumps(summary['text'], ensure_ascii=True)
    if kind == 'record':
        return f"{summary['type']} {{" + ', '.join(f'{k}: {describe(v)}' for k, v in summary['fields'].items()) + '}'
    return json.dumps(summary, ensure_ascii=True)
