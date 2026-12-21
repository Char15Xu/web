#!/usr/bin/env python3
"""Obsidian publishing: isolated previews and explicit, allowlisted releases."""
import argparse
import csv
import hashlib
import html
import http.server
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
import webbrowser
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
START, END = '<!-- obsidian:writings:start -->', '<!-- obsidian:writings:end -->'
MEDIA = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.avif', '.svg', '.mp4', '.webm', '.pdf'}


def scalar(value):
    value = value.strip()
    if value in ('true', 'false'):
        return value == 'true'
    if value.startswith('"'):
        return json.loads(value)
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value.split(' #', 1)[0].strip()


def frontmatter(text):
    """Read flat Obsidian properties; unsupported YAML fails explicitly."""
    match = re.match(r'\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)', text, re.S)
    if not match:
        return {}, text
    raw = match[1]
    if raw.lstrip().startswith('{'):
        return json.loads(raw), text[match.end():]
    data, key = {}, None
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        item = re.fullmatch(r'\s+-\s+(.+)', line)
        if item and key and isinstance(data[key], list):
            data[key].append(scalar(item[1]))
            continue
        field = re.fullmatch(r'([\w-]+):\s*(.*)', line)
        if not field:
            raise ValueError('Use flat properties and simple lists; nested/multiline YAML is unsupported.')
        key, value = field.groups()
        if key in data:
            raise ValueError(f'Duplicate property: {key}')
        if value in ('|', '>', '|-', '>-'):
            raise ValueError(f'{key}: use a single-line property.')
        if value.startswith('['):
            if not value.endswith(']'):
                raise ValueError(f'{key}: malformed list')
            data[key] = [scalar(v) for v in next(csv.reader([value[1:-1]], skipinitialspace=True))] if value != '[]' else []
        else:
            data[key] = scalar(value) if value else []
    return data, text[match.end():]


def inside(path, source):
    path = path.resolve()
    if not path.is_relative_to(source.resolve()):
        raise ValueError(f'Path leaves the website folder: {path.name}')
    return path


def validate_source(source):
    source = source.absolute()
    if source.name != 'website' or not source.is_dir() or source.is_symlink():
        raise ValueError('Source must be the dedicated website folder, never a vault root or symlink.')
    marker = inside(source / '.website-publishing.json', source)
    if not marker.is_file() or json.loads(marker.read_text()).get('purpose') != 'charles-website-only':
        raise ValueError('Dedicated website folder marker is missing. Refusing to scan this source.')
    return source.resolve()


def notes_in(source, drafts=False):
    notes, slugs = [], set()
    for path in sorted(source.rglob('*.md')):
        if any(p.startswith('.') or p in ('_templates', '_attachments') for p in path.relative_to(source).parts):
            continue
        inside(path, source)
        meta, body = frontmatter(path.read_text())
        if meta.get('publish') is not True and not (drafts and meta.get('status') == 'draft'):
            continue
        title, slug = meta.get('title'), meta.get('slug')
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f'{path.name}: title is required')
        if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
            raise ValueError(f'{path.name}: slug must be lowercase words separated by hyphens')
        if slug in slugs:
            raise ValueError(f'Duplicate slug: {slug}')
        slugs.add(slug)
        date = str(meta.get('date', ''))
        from datetime import date as date_type
        date_type.fromisoformat(date)
        tags = meta.get('tags', [])
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            raise ValueError(f'{path.name}: tags must be a list of text')
        description = meta.get('description', '')
        if not isinstance(description, str):
            raise ValueError(f'{path.name}: description must be text')
        notes.append(dict(path=path, title=title.strip(), slug=slug, date=date, tags=tags,
                          description=description, body=body, published=meta.get('publish') is True))
    return sorted(notes, key=lambda n: (n['date'], n['slug']), reverse=True)


def render_note(note, notes, source):
    assets = {}
    def resolve(target):
        target = unquote(target)
        candidates = [note['path'].parent / target, source / target]
        candidates = [inside(p, source) for p in candidates]
        found = {p for p in candidates if p.is_file()}
        if not found and '/' not in target:
            found = {path for p in source.rglob(target) if (path := inside(p, source)).is_file()}
        if len(found) != 1:
            raise ValueError(f"{note['path'].name}: missing or ambiguous attachment/link: {target}")
        return found.pop()

    def destination(target):
        if re.match(r'^(https?://|mailto:|tel:|#|/)', target):
            return target
        parts = urlsplit(target)
        path = resolve(parts.path)
        if path.suffix == '.md':
            linked = next((n for n in notes if n['path'].resolve() == path), None)
            if not linked:
                raise ValueError(f'{path.name}: linked note is not included in this release')
            return f"/writings/{linked['slug']}/" + ('#' + quote(parts.fragment) if parts.fragment else '')
        if path.suffix.lower() not in MEDIA:
            raise ValueError(f'Unsupported attachment: {path.name}')
        data = path.read_bytes()
        filename = hashlib.sha256(data).hexdigest()[:16] + path.suffix.lower()
        assets[filename] = data
        return './media/' + filename

    def wiki(match):
        embed, value = match.groups()
        target, _, label = value.partition('|')
        if '#' in target:
            raise ValueError('Wikilink heading/block references are not supported; use a Markdown anchor link.')
        if not Path(target).suffix:
            target += '.md'
        if embed and Path(target).suffix == '.md':
            raise ValueError('Note transclusion is unsupported; link the note instead.')
        url = destination(target)
        label = label if label and not re.fullmatch(r'\d+(x\d+)?', label) else Path(target).stem
        label = label.replace('[', '\\[').replace(']', '\\]')
        return ('!' if embed and Path(target).suffix.lower() not in {'.pdf', '.mp4', '.webm'} else '') + f'[{label}]({url})'

    def markdown_link(match):
        start, target, finish = match.groups()
        target = target[1:-1] if target.startswith('<') else target
        return start + destination(target) + finish

    # Preserve code examples verbatim; convert actual note links and attachments only.
    chunks = re.split(r'(```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]+`)', note['body'])
    for i in range(0, len(chunks), 2):
        text = chunks[i]
        if re.search(r'<(?:img|video|iframe|script)\b', text, re.I):
            raise ValueError('Use Markdown images/media links rather than raw HTML embeds in new notes.')
        text = re.sub(r'(!?\[[^\]\n]*\]\()(<[^>]+>|[^\s)]+)(\))', markdown_link, text)
        text = re.sub(r'(!?)\[\[([^\]]+)\]\]', wiki, text)
        chunks[i] = text
    body = ''.join(chunks).strip()
    first, _, rest = body.partition('\n')
    if first.strip() == '# ' + note['title']:
        body = rest.lstrip()
    return '# ' + note['title'] + '\n\n' + body + '\n', assets


def build(source, output, drafts=False):
    source = validate_source(source)
    notes = notes_in(source, drafts)
    # Resolve/validate the entire release before writing any output.
    rendered = [(n, *render_note(n, notes, source)) for n in notes]
    template = (ROOT / 'templates/writing/index.html').read_text()
    index = (output / 'index.html').read_text()
    if START not in index or END not in index:
        raise ValueError('Homepage publishing markers are missing')
    manifest_path = output / 'writings/manifest.json'
    old = json.loads(manifest_path.read_text()) if manifest_path.exists() else []
    for slug in old:
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
            raise ValueError('Invalid generated manifest')
    links = []
    for note, markdown, assets in rendered:
        page = output / 'writings' / note['slug']
        if page.exists() and note['slug'] not in old:
            raise ValueError(f'Refusing to overwrite unmanaged page: {page}')
        page.mkdir(parents=True, exist_ok=True)
        (page / 'index.html').write_text(template.replace('<title>Writing Title</title>', '<title>' + html.escape(note['title']) + ' · Charles Xu</title>'))
        (page / 'index.md').write_text(markdown)
        media = page / 'media'
        if media.exists():
            shutil.rmtree(media)
        for filename, data in assets.items():
            media.mkdir(exist_ok=True)
            (media / filename).write_bytes(data)
        tags = ''.join('<span class="writing-tag">' + html.escape(t) + '</span>' for t in note['tags'])
        links.append(f'<li><a href="/writings/{note["slug"]}/">{html.escape(note["title"])}</a> <span class="writing-detail"><span class="writing-tags">{tags}</span><span class="writing-description">{html.escape(note["description"])}</span></span></li>')
    slugs = [n['slug'] for n in notes]
    for slug in set(old) - set(slugs):
        shutil.rmtree(output / 'writings' / slug)
    manifest_path.parent.mkdir(exist_ok=True)
    manifest_path.write_text(json.dumps(slugs, indent=2) + '\n')
    before, tail = index.split(START, 1)
    _, after = tail.split(END, 1)
    (output / 'index.html').write_text(before + START + '\n' + '\n'.join(links) + '\n' + END + after)
    return notes, sorted(set(old) - set(slugs))


def copy_site(output):
    for name in ['index.html', 'assets', 'CS180', 'berkeley-computer-science', 'berkeley-applied-mathematics', 'columbia-computer-science', 'writings']:
        path = ROOT / name
        if path.is_dir():
            shutil.copytree(path, output / name, ignore=shutil.ignore_patterns('.DS_Store'))
        elif path.exists():
            shutil.copy2(path, output / name)


def git(*args, capture=False):
    return subprocess.run(['git', '-C', str(ROOT), *args], check=True, text=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['check', 'preview', 'publish'])
    parser.add_argument('--source', type=Path)
    parser.add_argument('--port', type=int, default=8001)
    parser.add_argument('--no-open', action='store_true', help='Do not open a browser automatically')
    args = parser.parse_args()
    config = ROOT / '.publish-local.json'
    source = args.source or Path(json.loads(config.read_text())['source'])
    source = validate_source(source)
    # Staging is outside the repository: private drafts can never be committed by this command.
    with tempfile.TemporaryDirectory(prefix='charles-writing-preview-') as temp:
        output = Path(temp)
        copy_site(output)
        notes, removed = build(source, output, drafts=args.command == 'preview')
        print('\n' + ('PREVIEW (includes drafts)' if args.command == 'preview' else 'PUBLIC RELEASE'))
        for note in notes:
            print(f'  {note["title"]} → /writings/{note["slug"]}/' + (' [draft]' if not note['published'] else ''))
        for slug in removed:
            print(f'  REMOVE /writings/{slug}/')
        if args.command == 'check':
            print('Validation passed. No repository or vault files changed.')
        elif args.command == 'preview':
            handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=str(output), **kw)
            with http.server.ThreadingHTTPServer(('127.0.0.1', args.port), handler) as server:
                url = f'http://127.0.0.1:{args.port}/#Writings'
                print(f'Preview: {url}\nPress Control-C to stop.', flush=True)
                if not args.no_open:
                    threading.Timer(.3, lambda: webbrowser.open(url)).start()
                try:
                    server.serve_forever()
                except KeyboardInterrupt:
                    pass
        else:
            if git('diff', '--cached', '--name-only', capture=True).strip():
                raise ValueError('Unrelated staged changes exist. Commit or unstage them before publishing.')
            # Do not hide unfinished website changes behind a successful publishing message.
            dirty = git('status', '--porcelain', '--untracked-files=normal', capture=True)
            if any(not line.endswith('.DS_Store') for line in dirty.splitlines()):
                raise ValueError('Commit the website setup/edits before publishing. Your draft preview is still available.')
            if git('branch', '--show-current', capture=True).strip() != 'main':
                raise ValueError('Publish from main so the existing GitHub Pages deployment receives the release.')
            git('fetch', 'origin', 'main')
            if subprocess.run(['git', '-C', str(ROOT), 'merge-base', '--is-ancestor', 'origin/main', 'HEAD']).returncode != 0:
                raise ValueError('origin/main has changes missing locally. Sync main before publishing.')
            pending = git('log', '--oneline', 'origin/main..HEAD', capture=True).strip()
            if pending:
                print('These committed website updates will also be pushed:\n' + pending)
            if input('\nPreview first. Type publish to send the listed release to xucharles.com: ').strip() != 'publish':
                print('Cancelled. Nothing changed.')
                return
            build(source, ROOT)
            git('add', '--', 'index.html', 'writings')
            # --quiet uses exit status 1 for changes; check without check=True.
            if subprocess.run(['git', '-C', str(ROOT), 'diff', '--cached', '--quiet']).returncode == 0:
                print('No content changes to publish.')
                return
            git('commit', '-m', 'Publish Obsidian writings')
            git('push', 'origin', 'main')
            print('Pushed. GitHub Pages will rebuild https://xucharles.com/.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f'Publishing stopped: {error}')
