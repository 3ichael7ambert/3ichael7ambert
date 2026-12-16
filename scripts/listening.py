"""Render both artist catalogs with real links, even when scripts are blocked."""
from music_discovery import catalog, services
from html import escape

def records(key):
    works = [r for r in catalog()[0] if key in r['artists']]
    groups = []
    for kind in ['Records','Tracks']:
        rows = []
        for work in works:
            if work['kind'] != kind:
                continue
            links = services(work)
            title = escape(work['title'])
            if work.get('release'):
                target = work['release'] + ('#' + work['anchor'] if kind == 'Tracks' else '')
                title = f'<a href="{target}">{title}</a>'
            sub = ' · '.join(filter(None,[work['year'],work['album'],work['credit']]))
            rows.append(f'<li id="{work["anchor"]}"><div><strong>{title}</strong><small>{escape(sub)}</small></div>'
                        f'<div class="listen-links">{links}</div></li>')
        label = 'Albums, EPs and singles' if kind == 'Records' else 'Individual tracks'
        groups.append(f'<details {"open" if kind=="Records" else ""}><summary>{label} · {len(rows)}</summary>'
                      f'<ul>{"".join(rows)}</ul></details>')
    name = 'A Rocket’s Intensity' if key=='ari' else '3ichael 7ambert'
    dz = '4803126' if key=='ari' else '4815243'
    return (f'<section class="listening" id="releases"><p class="eyebrow">{name}</p><h2>Find a recording</h2>'
            '<p><a href="/music/releases/">Browse releases by year</a> · '
            f'<a href="https://www.deezer.com/artist/{dz}">Listen on Deezer</a> · '
            '<a href="/books/spread-love-like-wildfire-sheet-music-and-guitar-tablature/">Sheet music and guitar tabs</a></p>'
            '<div class="record-search" hidden><label>Search music <input type="search" placeholder="Title, year or artist"></label>'
            '<label>Service <select><option value="">All services</option></select></label>'
            '<button type="button">Surprise me</button></div><p role="status"></p>'
            + ''.join(groups) + '</section><script defer src="/assets/listening.js?v=2"></script>')
