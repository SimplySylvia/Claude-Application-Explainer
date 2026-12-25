#!/usr/bin/env python3
"""Look around a repo before proposing a guide to it. Only reads, and creates nothing in the repo or beside it.

    python3 scan_repo.py <repo>

Prints what the app is made of, where its guide would go, and any guide it already has, for the scope card. The same facts
go into a status file in the system's temp folder, which the panel reads until the guide has a folder of its own.
Everything comes from file names, manifests and the README's first lines. What it doesn't recognise, it leaves out.
"""
import hashlib
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.console import utf8  # noqa: E402
from shared.guide_files import git, read, write  # noqa: E402
from start.new_guide import slugify  # noqa: E402
from start.new_hub import guides_beside, hubs_beside  # noqa: E402

# How each package is named in a manifest, and what to call it.
CLIENT = {'next': 'Next.js', 'nuxt': 'Nuxt', '@remix-run/react': 'Remix', 'react-native': 'React Native', 'expo': 'Expo',
          'react': 'React', 'vue': 'Vue', 'svelte': 'Svelte', '@angular/core': 'Angular', 'solid-js': 'Solid',
          'electron': 'Electron', 'vite': 'Vite', 'webpack': 'webpack'}
API = {'express': 'Express', 'fastify': 'Fastify', '@nestjs/core': 'NestJS', 'koa': 'Koa', 'hono': 'Hono', '@trpc/server': 'tRPC',
       'graphql': 'GraphQL', 'django': 'Django', 'flask': 'Flask', 'fastapi': 'FastAPI', 'rails': 'Rails', 'sinatra': 'Sinatra',
       'laravel/framework': 'Laravel', 'github.com/gin-gonic/gin': 'Gin', 'actix-web': 'Actix', 'axum': 'Axum'}
DATA = {'pg': 'PostgreSQL', 'postgres': 'PostgreSQL', 'psycopg': 'PostgreSQL', 'psycopg2': 'PostgreSQL',
        'psycopg2-binary': 'PostgreSQL', 'mysql2': 'MySQL', 'mysqlclient': 'MySQL', 'mongoose': 'MongoDB', 'mongodb': 'MongoDB',
        'pymongo': 'MongoDB', 'better-sqlite3': 'SQLite', 'sqlite3': 'SQLite', 'redis': 'Redis', 'ioredis': 'Redis',
        '@prisma/client': 'Prisma', 'drizzle-orm': 'Drizzle', 'typeorm': 'TypeORM', 'sqlalchemy': 'SQLAlchemy'}
JOBS = {'bullmq': 'BullMQ', 'bull': 'Bull', 'celery': 'Celery', 'sidekiq': 'Sidekiq', 'inngest': 'Inngest', 'rq': 'RQ'}
GROUPS = (('Client', CLIENT), ('API', API), ('Data', DATA), ('Jobs', JOBS))
# Which database is behind an ORM. The package doesn't say, but a Prisma schema, a Drizzle config or a compose file does.
ENGINES = {'postgresql': 'PostgreSQL', 'postgres': 'PostgreSQL', 'postgis': 'PostgreSQL', 'pgvector': 'PostgreSQL',
           'timescaledb': 'PostgreSQL', 'mysql': 'MySQL', 'mariadb': 'MariaDB', 'sqlite': 'SQLite', 'turso': 'SQLite',
           'sqlserver': 'SQL Server', 'mongodb': 'MongoDB', 'mongo': 'MongoDB', 'cockroachdb': 'CockroachDB',
           'cockroach': 'CockroachDB', 'redis': 'Redis', 'valkey': 'Valkey'}
NAMED_IN = ((r'\.prisma$', r'^\s*datasource\s+\w+\s*\{[^}]*?^\s*provider\s*=\s*"(\w+)"'),
            (r'(^|/)drizzle\.config\.\w+$', r'''\bdialect:\s*['"](\w+)['"]'''),
            (r'(^|/)(docker-)?compose(\.[\w-]+)*\.ya?ml$', r'''^\s*(?:-\s*)?image:\s*['"]?(?:[\w.:-]+/)*([a-z]+)(?=[:@'"\s]|$)'''))
# Parts of a repo that aren't the app: what they use or start says nothing about it.
ASIDE = re.compile(r'(^|/)(tests?|__tests__|e2e|fixtures|__fixtures__|examples?|templates?|node_modules|vendor)/', re.I)
# A script that runs a worker, and not one that builds, tests or watches it: `worker`, `start:worker`, `email-worker:prod`.
WORKER = re.compile(r'^(?:start[:-])?((?!(?:dev|build|test|lint|watch|debug|deploy|typecheck|stop)[:-])[\w-]+[:-])?workers?(?:[:-](?:start|prod))?$')
SITE_HOSTS = {'Vercel', 'Netlify'}      # they host a site, so a worker next to it is one more thing to deploy
# A README that says the project itself is over. A sentence has to name the project: "Node 16 is no longer supported" isn't that.
RETIRED = re.compile(r'^\W*(?:deprecated|archived|unmaintained|abandoned|discontinued)\b(?=\W*(?:$|[:.!—–-]))'
                     r'|\b(?:project|repo|repository|package|library|app|application|plugin|module|tool) (?:is|has been)(?: \w+)? '
                     r'(?:deprecated|archived|unmaintained|abandoned|discontinued|retired)\b'
                     r'|\b(?:project|repo|repository|package|library|app|application|plugin|module|tool) is (?:no longer|not)(?: being)?'
                     r'(?: actively)? (?:maintained|supported|developed)\b', re.I)
NEAR_THE_TOP = 15                       # lines with text in them: further down, it's about a part of the project
MANY_FILES, MANY_DEPLOYS = 1000, 3      # past either, one researcher per area is worth it


def packages(repo, files):
    """Read the packages that every manifest asks for.

    Parameters
    ----------
    repo : str
        The repo.
    files : list of str
        Its files.

    Returns
    -------
    dict
        The major version, or nothing, by package name in lowercase.
    """
    found = {}

    def add(name, version):  # numpydoc ignore=GL08
        major = re.search(r'\d+', version or '')
        found.setdefault(name.lower(), major.group(0) if major else '')
    for path in sorted(files, key=lambda p: (p.count('/'), p)):
        name, text = os.path.basename(path), ''
        if name in ('package.json', 'requirements.txt', 'pyproject.toml', 'Gemfile', 'go.mod', 'composer.json', 'Cargo.toml'):
            text = read(os.path.join(repo, path))
        if name in ('package.json', 'composer.json'):
            try:
                data = json.loads(text)
            except ValueError:
                continue
            for key in ('dependencies', 'devDependencies', 'require'):
                for pkg, version in (data.get(key) or {}).items():
                    add(pkg, str(version))
        elif name == 'requirements.txt':
            for pkg, version in re.findall(r'^([\w.-]+)(?:\[[^\]]*\])?\s*(?:[=~<>!]=?=?\s*([\d.]+))?', text, re.M):
                add(pkg, version)
        elif name == 'pyproject.toml':
            for pkg, version in re.findall(r'^\s*"?([\w.-]+)(?:\[[^\]]*\])?\s*(?:=\s*"|[=~<>!]=\s*)?\^?([\d.]*)', text, re.M):
                add(pkg, version)
        elif name == 'Gemfile':
            for pkg, version in re.findall(r'''^\s*gem ['"]([\w-]+)['"](?:,\s*['"][^\d'"]*([\d.]+))?''', text, re.M):
                add(pkg, version)
        elif name == 'go.mod':
            for pkg, version in re.findall(r'^\s*(?:require )?([\w./-]+) v([\d.]+)', text, re.M):
                add(pkg, version)
        elif name == 'Cargo.toml':
            for pkg, version in re.findall(r'^([\w-]+)\s*=\s*(?:"|\{[^}\n]*version\s*=\s*")([\d.]+)', text, re.M):
                add(pkg, version)
    return found


def databases(repo, files):
    """Find the databases that the repo's settings name.

    Parameters
    ----------
    repo : str
        The repo.
    files : list of str
        Its files.

    Returns
    -------
    list of str
        What to call each, once, in the order of NAMED_IN.
    """
    found = []
    for where, names in NAMED_IN:
        for path in files:
            if re.search(where, path) and not ASIDE.search(path):
                for name in re.findall(names, read(os.path.join(repo, path)), re.M):
                    if name in ENGINES and ENGINES[name] not in found:
                        found.append(ENGINES[name])
    return found


def processes(repo, files):
    """Find what the app runs as, from the scripts in each package.json.

    Parameters
    ----------
    repo : str
        The repo.
    files : list of str
        Its files.

    Returns
    -------
    tuple of list of str
        The commands that start a site or server, and the ones that start a worker.
    """
    starts, workers, root = [], [], ''
    for path in files:
        if os.path.basename(path) != 'package.json' or ASIDE.search(path):
            continue
        try:
            data = json.loads(read(os.path.join(repo, path)))
            scripts = {k: str(v) for k, v in (data.get('scripts') or {}).items()}
        except (ValueError, AttributeError):
            continue
        folder = os.path.dirname(path)
        place = f' in {folder}' if folder else ''
        if scripts.get('start') and not re.search(r'\bwatch\b|storybook', scripts['start']):
            starts.append('npm start' + place)
            if not folder and ('workspaces' in data or 'pnpm-workspace.yaml' in files):
                root = starts[-1]
        jobs = {}
        for name in scripts:
            if WORKER.match(name):
                jobs.setdefault(re.sub(r'^start[:-]|[:-](?:start|prod)$', '', name), f'npm run {name}{place}')
        workers += jobs.values()
    if root and len(starts) > 1:        # the root of a workspace only starts the others
        starts.remove(root)
    return starts, workers


def shipping(repo, files):
    """Work out how the app ships.

    Parameters
    ----------
    repo : str
        The repo.
    files : list of str
        Its files.

    Returns
    -------
    tuple
        The names of what ships it, how many things there are to deploy, and the commands among those that no file for deploying
        accounts for.
    """
    images = [p for p in files if re.search(r'(^|/)(Dockerfile|Containerfile)(\.[\w-]+)?$', p)]
    hosts = [(r'(^|/)vercel\.json$', 'Vercel'), (r'(^|/)netlify\.toml$', 'Netlify'), (r'(^|/)fly\.toml$', 'Fly.io'),
             (r'(^|/)serverless\.ya?ml$', 'Serverless'), (r'(^|/)railway\.(json|toml)$', 'Railway')]
    # These list what they run, so each of those is one to deploy. A Procfile's release step runs once and ends.
    lists = [(r'(^|/)Procfile$', 'Procfile', r'^(?!release:)[\w-]+:'),
             (r'(^|/)render\.ya?ml$', 'Render', r'^\s*(?:-\s*)?type:\s*(?:web|worker|pserv|cron)\b')]
    ways = [name for rx, name in ((r'^\.github/workflows/.+\.ya?ml$', 'GitHub Actions'), (r'^\.gitlab-ci\.yml$', 'GitLab CI'),
                                  (r'^\.circleci/', 'CircleCI'), (r'(^|/)Jenkinsfile$', 'Jenkins'), (r'\.tf$', 'Terraform'))
            if any(re.search(rx, p) for p in files)]
    if images:
        ways.append(f'{len(images)} Docker image' + ('' if len(images) == 1 else 's'))
    deploys, on_hosts = len(images), []
    for rx, name in hosts:
        n = sum(bool(re.search(rx, p)) for p in files)
        if n:
            on_hosts.append(name)
            deploys += n
    for rx, name, one in lists:
        texts = [read(os.path.join(repo, p)) for p in files if re.search(rx, p)]
        if texts:
            on_hosts.append(name)
            deploys += sum(max(1, len(re.findall(one, t, re.M))) for t in texts)
    starts, workers = processes(repo, files)
    if not deploys:
        runs = starts + workers
    else:
        runs = [] if images or set(on_hosts) - SITE_HOSTS else workers
    return ways + on_hosts, deploys + len(runs), runs


def readme(repo):
    """Read the repo's README.

    Parameters
    ----------
    repo : str
        The repo.

    Returns
    -------
    str
        Its text, or nothing when there is none.
    """
    return next(filter(None, (read(os.path.join(repo, name)) for name in ('README.md', 'readme.md', 'Readme.md'))), '')


def retired(text):
    """Find where a README says the project is deprecated or no longer maintained.

    Parameters
    ----------
    text : str
        The README.

    Returns
    -------
    str
        That line without its markup, or nothing.
    """
    for line in [t for t in text.splitlines() if t.strip()][:NEAR_THE_TOP]:
        plain = re.sub(r'<[^>]+>|!?\[([^\]]*)\]\([^)]*\)', r'\1', line)
        plain = re.sub(r'^[^\w"\']+|[*_`]+', '', plain).strip()
        if RETIRED.search(plain):
            return plain if len(plain) <= 120 else plain[:119].rstrip() + '…'
    return ''


def app_name(repo):
    """Guess what the app is called.

    Parameters
    ----------
    repo : str
        The repo.

    Returns
    -------
    str
        The README's title when it is short, or else the folder's name.
    """
    title = re.search(r'^#\s+(.+?)\s*$', readme(repo), re.M)
    if title:
        text = re.sub(r'<[^>]+>|!?\[([^\]]*)\]\([^)]*\)', r'\1', title.group(1)).strip('`*_ ')
        if 0 < len(text) <= 30:
            return text
    return re.sub(r'[-_]+', ' ', os.path.basename(repo)).strip().title()


def scan(repo):
    """Look around a repo.

    Parameters
    ----------
    repo : str
        The repo.

    Returns
    -------
    dict
        A status, as progress.py describes it, at its ``scope`` stage.
    """
    files = [p for p in (git(repo, 'ls-files', '-z') or '').split('\0') if p]
    have = packages(repo, files)
    app = app_name(repo)
    found = [['App', app]]
    over = retired(readme(repo))
    if over:
        found.append(['README says', over])
    for label, names in GROUPS:
        items = databases(repo, files) if label == 'Data' else []
        for pkg, name in names.items():
            if pkg in have and not any(i.split(' ')[0] == name.split(' ')[0] for i in items):
                items.append(f'{name} {have[pkg]}'.strip() if label in ('Client', 'API') else name)
        if items:
            found.append([label, ', '.join(items)])
    ways, deploys, runs = shipping(repo, files)
    if ways:
        found.append(['Ships with', ', '.join(ways)])
    if runs:
        found.append(['Runs as', ', '.join(runs) + ' (from package.json; no file says where)'])
    parent, slug = os.path.dirname(repo), slugify(app)
    commit = git(repo, 'rev-parse', '--short', 'HEAD', check=False)
    return dict(stage='scope', app=app, repo=dict(name=os.path.basename(repo), commit=(commit or '').strip()), files=len(files),
                deploys=deploys, found=found, guide=os.path.join(parent, f'{slug}-guide'),
                have=[os.path.join(parent, os.path.basename(g)) for g in guides_beside(os.path.join(parent, '.none'), repo)],
                hubs=hubs_beside(repo, repo), researchers=len(files) > MANY_FILES or deploys > MANY_DEPLOYS)


def main():
    """Look around the repo named on the command line, and print what was found."""
    utf8()
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'):
        sys.exit(__doc__)
    repo = os.path.realpath(os.path.expanduser(sys.argv[1]))
    if git(repo, 'rev-parse', '--git-dir', check=False) is None:
        sys.exit(f'{repo} is not a git repo. A guide records the commit it was built from, so it needs one.')
    s = scan(repo)
    path = os.path.join(tempfile.gettempdir(), 'explainer-' + hashlib.sha256(repo.encode()).hexdigest()[:12], 'status.json')
    write(path, json.dumps(s, indent=1, ensure_ascii=False) + '\n')
    print('explainer-status: ' + path.replace(os.sep, '/'))
    print(f'{s["repo"]["name"]} @ {s["repo"]["commit"] or "no commits yet"} · {s["files"]} files · '
          + (f'{s["deploys"]} thing{"" if s["deploys"] == 1 else "s"} to deploy' if s['deploys'] else 'no sign of anything to deploy'))
    for label, text in s['found']:
        print(f'  {label:<11} {text}')
    print(f'\nThe guide would go in   {s["guide"]}' + ('   (taken: it already exists)' if os.path.exists(s['guide']) else ''))
    for g in s['have']:
        print(f'Already has a guide     {g}')
    for h in s['hubs']:
        print(f'Already has a hub       {h}')
    print('Research                ' + ('one repo-researcher per area, in parallel' if s['researchers'] else 'small enough to read yourself'))


if __name__ == '__main__':
    main()
