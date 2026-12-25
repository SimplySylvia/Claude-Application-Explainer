#!/usr/bin/env python3
"""Add Lucide icons to a guide's engine.

    python3 fetch_icons.py <guide>/build key=lucide-name [key=lucide-name ...]
    e.g. python3 fetch_icons.py ~/acme-guide/build cart=shopping-cart invoice=receipt-text

Downloads each <lucide-name>.svg from unpkg (lucide-static) into build/icons/ and registers the key in build/page/icons.py.
Browse names at https://lucide.dev/icons/.
"""
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from start.update_engine import icon_files, icons_file, register_icon  # noqa: E402
from shared.console import utf8  # noqa: E402

URL = 'https://unpkg.com/lucide-static@1.96.0/icons/{}.svg'


def main():
    """Fetch and register every ``key=name`` on the command line."""
    utf8()
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    build = os.path.abspath(os.path.expanduser(sys.argv[1]))
    registry = icons_file(build)
    with open(registry, encoding='utf-8') as f:
        src = f.read()
    for pair in sys.argv[2:]:
        key, name = pair.split('=', 1)
        if not re.fullmatch(r'\w+', key) or not re.fullmatch(r'[a-z0-9-]+', name):
            sys.exit(f'{pair}: use key=lucide-name, such as cart=shopping-cart')
        body = urllib.request.urlopen(URL.format(name), timeout=30).read().decode()
        if '<svg' not in body:
            sys.exit(f'{URL.format(name)} is not an icon')
        with open(os.path.join(build, 'icons', name + '.svg'), 'w', encoding='utf-8') as f:
            f.write(body)
        if key in icon_files(src):
            print(f'{key} already registered; file updated')
            continue
        src = register_icon(src, key, name)
        print(f'added {key} -> {name}')
    with open(registry, 'w', encoding='utf-8') as f:
        f.write(src)


if __name__ == '__main__':
    main()
