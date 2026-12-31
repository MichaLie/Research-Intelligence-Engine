"""Generate role inputs and record the origin of a separate first reading.

python3 scripts/review.py prepare SESSION
python3 scripts/review.py record SESSION --route fresh --source "tool and model"
python3 scripts/review.py record SESSION --route skipped --source "why"
python3 scripts/review.py show SESSION

The investigator receives only the contents of investigator.txt via a fresh
context. A receipt records declared routing, not proof of isolation.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
from _md import ids_in
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = re.compile(r'^## (\d+) · [^\r\n]+$', re.M)
OUTPUTS = ('analyst.md', 'evidence-*.md', 'critic-round-*.md', 'agents-synthesis.md')
ROUTES = {'fresh': 'Question only, fresh context reported', 'shared': 'Context shared or uncertain',
          'skipped': 'No independent reading'}
EXTRACTIONS = {'coordinator': 'Coordinator extraction, prior visible',
               'separate': 'Separate source reader reported',
               'shared': 'Source reader with shared or uncertain context'}


def read(path):
    return path.read_text(encoding='utf-8') if path.is_file() else ''


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record_extraction(folder, route):
    """Keep provenance distinct from the existence of an evidence table."""
    meta = {'route': route, 'report': digest(folder / 'evidence-sources.md')}
    path = folder / 'source-route.json'
    if path.exists():
        if json.loads(read(path)) != meta:
            raise ValueError('The source route or its report changed. Preserve the earlier record.')
        return
    with path.open('x', encoding='utf-8') as f:
        json.dump(meta, f, indent=2)


def extraction(folder):
    folder = Path(folder)
    if not read(folder / 'evidence-sources.md').strip():
        return 'No same-paper report.'
    receipt = folder / 'source-route.json'
    if not receipt.exists():
        return 'Same-paper evidence, extraction route unconfirmed.'
    try:
        record = json.loads(read(receipt))
        if record['report'] == digest(folder / 'evidence-sources.md'):
            return EXTRACTIONS[record['route']] + '.'
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return 'Same-paper report or receipt changed. Extraction route unconfirmed.'


def fields(text):
    matches = list(FIELDS.finditer(text))
    if [m[1] for m in matches] != list('123456') or len(re.findall(r'^## ', text, re.M)) != 6:
        raise ValueError('Keep all six numbered headings in brief.md, in order.')
    return [text[m.end():matches[i+1].start() if i+1 < len(matches) else None].strip()
            for i, m in enumerate(matches)]


def check_question(q):
    if not q or len(q.splitlines()) != 1 or len(q) > 700:
        raise ValueError('Put just the neutral question on one line in section 1.')
    if re.search(r'(?i)\b(?:my (?:guess|hypothesis)|I (?:expect|believe|suspect|think)|confidence(?!\s+intervals?\b))\b|\d+\s*%\s*(?:sure|confident)', q):
        raise ValueError('Possible expectation in the question. Ask the author to separate it out.')


def inputs(folder):
    """Build by whitelisting the question only. Never redact a copy of the brief."""
    seals = json.loads(read(folder/'seals.json') or '{}').get('brief.md', [])
    if not seals or digest(folder/'brief.md') != seals[-1]['sha256']:
        raise ValueError('The current brief must be sealed before preparing any role input.')
    values = fields(read(folder/'brief.md'))
    q = values[0]
    check_question(q)
    prompt = read(ROOT/'roles/investigator.md').strip() + '\n' + q + '\n'
    # Keep the original headings for the other roles and deliberately omit section 2.
    template = 'challenge.md' if read(folder/'workflow.txt').strip() == 'challenge' else 'brief.md'
    labels = [m[0] for m in FIELDS.finditer(read(ROOT/'templates'/template))]
    case = '\n\n'.join(f'{labels[i]}\n\n{values[i]}' for i in (0, 2, 3, 4, 5))
    return {'investigator.txt': prompt, 'case.md': case + '\n'}


def prepare(folder):
    if (folder/'investigator.json').exists():
        raise ValueError('First reading already recorded. Use show. Start a new session for a different question.')
    for name, value in inputs(folder).items():
        (folder/name).write_text(value, encoding='utf-8')


def record(folder, route, source):
    if not source.strip() or '\n' in source:
        raise ValueError('Name the actual tool/model, unknown, or the reason for skipping on one line.')
    for name, expected in inputs(folder).items():
        if read(folder/name) != expected:
            raise ValueError('Role inputs missing or changed. Prepare again and check what was sent.')
    first = folder/'independent.md'
    if route == 'skipped' and first.exists():
        raise ValueError('A response exists. Record a shared context if its origin is uncertain.')
    if route != 'skipped':
        text = read(first)
        for label in ('Framing', 'Alternatives', 'Discriminator', 'Search'):
            if not re.search(r'^## '+label+r'[ \t]*\n\s*(?!#)\S', text, re.M):
                raise ValueError('Missing or empty section in independent.md: ' + label)
    if route == 'fresh' and any(any(folder.glob(pattern)) for pattern in OUTPUTS):
        raise ValueError('Other role outputs already present. Record this as shared.')
    files = ['brief.md', 'investigator.txt', 'case.md']
    if route != 'skipped':
        files.append('independent.md')
    receipt = {'route':route, 'source':source.strip(), 'time':dt.datetime.now(dt.timezone.utc).isoformat(),
               'hashes':{name:digest(folder/name) for name in files}}
    with (folder/'investigator.json').open('x', encoding='utf-8') as f:
        json.dump(receipt, f, ensure_ascii=False, indent=2)


def reading(folder):
    """One description shared by the dashboard and second reader."""
    folder = Path(folder)
    path = folder/'investigator.json'
    if not path.exists():
        return 'No recorded first reading.', None
    try:
        meta = json.loads(read(path))
        names = {'brief.md', 'case.md', 'investigator.txt'}
        # Comparison mode explicitly reseals after the agents have worked.
        if ('**Mode:** agents-first' in read(folder/'status.md') and
                len(json.loads(read(folder/'seals.json') or '{}').get('brief.md', [])) > 1):
            first = folder/'versions/brief-v1.md'
            last = json.loads(read(folder/'seals.json'))['brief.md'][-1]
            if (digest(first) != meta['hashes']['brief.md'] or
                    digest(folder/'brief.md') != last['sha256'] or
                    fields(read(first))[0] != fields(read(folder/'brief.md'))[0]):
                raise ValueError
            meta['hashes']['brief.md'] = digest(folder/'brief.md')
        if meta['route'] != 'skipped':
            names.add('independent.md')
        if set(meta['hashes']) != names or any(digest(folder/n) != meta['hashes'][n] for n in names):
            raise ValueError
        if meta['route'] == 'skipped' and (folder/'independent.md').exists():
            raise ValueError
        when = dt.datetime.fromisoformat(meta['time']).astimezone(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
        return f"{ROUTES[meta['route']]} · {meta['source']} · {when}. Isolation cannot be verified from files.", meta['route']
    except (OSError, KeyError, TypeError, ValueError):
        return 'Missing or changed first reading, inputs or receipt. Treat independence as unknown.', 'invalid'


def original(folder):
    """Use the first sealed, filled brief. In comparison mode v1 has only the question."""
    folder = Path(folder)
    seals = json.loads(read(folder/'seals.json') or '{}').get('brief.md', [])
    for i, seal in enumerate(seals, 1):
        p = folder/'versions'/f'brief-v{i}.md'
        if not p.is_file() or digest(p) != seal.get('sha256'):
            return 'Original brief unavailable or changed.'
        try:
            values = fields(read(p))
        except ValueError:
            return 'Original brief could not be separated into sections.'
        if values[1] or values[2]:
            return f"Sealed brief v{i}\n\n{values[1] or '(no expectation)'}\n\n{values[2] or '(no test specified)'}"
    return 'No sealed expectation or test recorded.'


def source_packet(folder):
    """Use only the original identifiers. No notes, stances, file paths or hypothesis."""
    items = set()
    for line in read(folder/'my-papers.txt').splitlines():
        # A note or accidental extra line must never enter a role request.
        dois, pmids = ids_in(line, line)
        if len(dois) + len(pmids) == 1:
            if dois and re.fullmatch(r'(?:DOI[: ]+)?10\.\d{4,9}/[^\s]+', line.strip(), re.I):
                items.add('DOI ' + next(iter(dois)))
            elif pmids and re.fullmatch(r'(?:PMID[: ]+)?\d{1,9}', line.strip(), re.I):
                items.add('PMID ' + next(iter(pmids)))
    if not items:
        raise ValueError('No unambiguous original paper identifiers. Record a gap instead.')
    q = inputs(folder)['investigator.txt'].strip().splitlines()[-1]
    packet = read(ROOT/'roles/source-reader.md').strip() + '\n\n' + q + '\n' + '\n'.join(sorted(items)) + '\n'
    path = folder/'source-request.txt'
    if path.exists() and read(path) != packet:
        raise ValueError('The source set changed. Keep the first request with its original report.')
    path.write_text(packet, encoding='utf-8')
    return packet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare','record','show','sources'])
    parser.add_argument('session', type=Path)
    parser.add_argument('--route', choices=ROUTES)
    parser.add_argument('--source')
    args = parser.parse_args()
    folder = args.session
    try:
        if args.action == 'prepare':
            prepare(folder)
            print('Review this exact packet before dispatch. Send no file or session path.\n')
            print(read(folder/'investigator.txt'))
        elif args.action == 'sources':
            print(source_packet(folder))
        elif args.action == 'record':
            if not args.route or not args.source:
                parser.error('record requires --route and --source')
            record(folder, args.route, args.source)
            print(reading(folder)[0])
        else:
            print(reading(folder)[0], original(folder), sep='\n\n')
    except (OSError, ValueError, KeyError) as e:
        parser.error(str(e))


if __name__ == '__main__':
    main()
