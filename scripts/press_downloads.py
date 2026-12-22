"""Package only public, explicitly selected press assets."""
from html import escape
from pathlib import PurePosixPath
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ORIGIN = 'https://3ichael7ambert.com'
WELCOME = ('Journalists, bloggers, reviewers and editorial publishers are welcome to feature this work and reproduce the original materials supplied here for editorial coverage. No advance permission needed; please credit the artist and link to the relevant project when practical.')
LIMITS = ('Copyright stays with the respective rights holders. This invitation does not grant rights over unrelated third-party or collaborator material, commercial resale, implied endorsement, or redistribution of complete games, books, music recordings or source files. For other uses, contact the artist.')

def editorial_section(credit):
    return ('<section aria-labelledby="editorial-use"><h2 id="editorial-use">Editorial use welcome</h2>'
            f'<p>{escape(WELCOME)}</p><p><strong>Suggested credit:</strong> {escape(credit)}</p>'
            f'<p>{escape(LIMITS)}</p></section>')

def build_press_downloads(output, route, stem, facts, images):
    dest = output / route.strip('/')
    dest.mkdir(parents=True, exist_ok=True)
    assets = []
    for url, name, credit in images:
        if not url.startswith('/assets/media/') or PurePosixPath(name).name != name or any(n == name for _, n, _ in assets):
            raise ValueError(f'Invalid press asset {url}')
        path = output / url.lstrip('/')
        if not path.is_file():
            raise ValueError(f'Missing public press asset {url}')
        assets.append((path, name, credit))
    facts += '\n\nEDITORIAL USE\n' + WELCOME + '\n' + LIMITS + '\n\nIMAGE CREDITS\n'
    facts += '\n'.join(f'{name} — {credit}\n{ORIGIN}{url}' for url, name, credit in images) + '\n'
    txt = stem + '.txt'
    archive = stem + '.zip'
    (dest / txt).write_text(facts, encoding='utf-8')
    with ZipFile(dest / archive, 'w') as bundle:
        def add(name, data):
            entry = ZipInfo(name, (2026, 12, 22, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            bundle.writestr(entry, data)
        add(txt, facts.encode('utf-8'))
        for path, name, _ in assets:
            add(name, path.read_bytes())
    return (f'<p class="page-turn"><a class="button" href="{route}{archive}" download>Download press kit (ZIP)</a>'
            f'<a href="{route}{txt}" download>Download bio, facts and credits (TXT)</a></p>')
