#!/usr/bin/env python3
"""
linkcheck.py - check every relative link and #anchor in the KB's Markdown.

    python tools/linkcheck.py <repo root>
    python tools/linkcheck.py .            # from the repo root

Walks every `.md` file under the root (skipping `.git`, `.claude` and
`node_modules`) and checks each relative link it finds: Markdown links,
images, and HTML `<a href>`. It reports:

    MISSING FILE     the linked file or folder does not exist
    MISSING ANCHOR   the `#fragment` matches no heading (or `<a name/id>`) in
                     the target .md, by GitHub's heading-slug rules
    ODD FRAGMENT     a `#fragment` on a non-Markdown file that isn't a line
                     reference like `#L12` or `#L12-L20`

Links inside code spans and fenced blocks are skipped, and so are absolute
URLs (`http:`, `mailto:` and the like): nothing is fetched.

Slugs follow GitHub: lower-case, spaces become `-`, letters, digits, `-`
and `_` stay, combining marks stay (so an emoji heading's U+FE0F survives,
as GitHub keeps it), everything else is dropped, and a repeated heading
gets `-1`, `-2`... Written for the 2026-11-30 reader audit (see
meta/research-log.md), which it took to zero problems.

READ-ONLY. Prints one `file:line  KIND  target` per problem, then the count
on stderr. Exit code 0 when clean, 1 when anything is broken.
"""
import os
import re
import sys
import unicodedata
from urllib.parse import unquote

LINK = re.compile(r'(?<!\!)\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)')
IMG = re.compile(r'!\[[^\]]*\]\(\s*<?([^)\s>]+)>?\s*\)')
HREF = re.compile(r'<a\s[^>]*href="([^"]+)"', re.I)
ANCHOR_TAG = re.compile(r'<a\s[^>]*(?:name|id)="([^"]+)"', re.I)
HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
FENCE = re.compile(r'^\s*(```|~~~)')
SKIP_DIRS = ('.git', '.claude', 'node_modules')


def slugify(text):
    """A heading's anchor, the way GitHub builds it."""
    # strip markdown: links -> text, code ticks, emphasis
    text = re.sub(r'!\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = text.replace('`', '')
    text = text.lower()
    out = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch in ' -_':
            out.append('-' if ch == ' ' else ch)
        elif cat[0] in 'LN' or cat == 'Mn':
            out.append(ch)
        # everything else (punct, symbols, emoji) dropped
    return ''.join(out)


def anchors_of(path, cache={}):
    """Every anchor a .md file offers: heading slugs and <a name/id>. None if unreadable."""
    if path in cache:
        return cache[path]
    seen = {}
    result = set()
    in_fence = False
    try:
        lines = open(path, encoding='utf-8').read().splitlines()
    except Exception:
        cache[path] = None
        return None
    for line in lines:
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in ANCHOR_TAG.finditer(line):
            result.add(m.group(1))
        m = HEADING.match(line)
        if m:
            s = slugify(m.group(2))
            if s in seen:
                seen[s] += 1
                result.add(f'{s}-{seen[s]}')
            else:
                seen[s] = 0
                result.add(s)
    cache[path] = result
    return result


def md_files(root):
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith('.md'):
                yield os.path.join(dp, f)


def check(root):
    """[(file relative to root, line, kind, target)] for every broken link."""
    problems = []
    for path in md_files(root):
        rel = os.path.relpath(path, root).replace('\\', '/')
        in_fence = False
        for i, line in enumerate(open(path, encoding='utf-8').read().splitlines(), 1):
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            scan = re.sub(r'`[^`]*`', lambda m: ' ' * len(m.group(0)), line)
            targets = [m.group(1) for m in LINK.finditer(scan)]
            targets += [m.group(1) for m in IMG.finditer(scan)]
            targets += [m.group(1) for m in HREF.finditer(scan)]
            for t in targets:
                if re.match(r'^[a-z][a-z0-9+.-]*:', t, re.I):
                    continue  # http:, mailto:, etc.
                frag = None
                if '#' in t:
                    t, frag = t.split('#', 1)
                t = unquote(t)
                if t == '':
                    target = path
                else:
                    target = os.path.normpath(os.path.join(os.path.dirname(path), t))
                if not os.path.exists(target):
                    problems.append((rel, i, 'MISSING FILE', t + ('#' + frag if frag else '')))
                    continue
                if frag and target.endswith('.md'):
                    frag_u = unquote(frag)
                    a = anchors_of(target)
                    if a is not None and frag_u not in a and frag_u.lower() not in a:
                        problems.append((rel, i, 'MISSING ANCHOR', (t or '(self)') + '#' + frag))
                elif frag and not re.match(r'^L\d+(-L\d+)?$', frag):
                    if not target.endswith('.md'):
                        problems.append((rel, i, 'ODD FRAGMENT', t + '#' + frag))
    return sorted(problems)


def main(argv):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    args = argv[1:]
    if not args or '-h' in args or '--help' in args:
        print(__doc__)
        return 0
    root = args[0]
    if not os.path.isdir(root):
        print(f'  ! not a folder: {root}')
        return 2
    problems = check(root)
    for p in problems:
        print(f'{p[0]}:{p[1]}  {p[2]}  {p[3]}')
    print(f'-- {len(problems)} problems', file=sys.stderr)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
