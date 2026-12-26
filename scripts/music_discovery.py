"""One listing per recording and one permalink per matched multi-track release."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from html import escape
from pathlib import Path
import json
import re

from book_discovery import breadcrumbs

RELEASES = '/music/releases/'
ARI = '/music/a-rockets-intensity/'
MUSIC = '/music/'
ARTIST = 'A Rocket’s Intensity'


def slug(text):
    return re.sub('[^a-z0-9]+', '-', text.lower().replace("'", '').replace('’','')).strip('-')


def apple_album(work):
    url = work['links'].get('Apple Music','')
    m = re.search(r'/album/(?:[^/?]+/)?([0-9]+)(?:\?|$)',url)
    return m[1] if m else ''


@lru_cache(maxsize=1)
def catalog():
    path = Path(__file__).resolve().parents[1]/'data'/'listening-index.json'
    rows = json.loads(path.read_text(encoding='utf8'))
    tracks = defaultdict(list)
    albums = []
    anchors = set()
    for row in rows:
        stable = json.dumps([row[f] for f in ['title','credit','year','album','kind']],ensure_ascii=False)
        prefix = 'track' if row['kind']=='Tracks' else 'record'
        anchor = prefix+'-'+slug(row['title'])[:48]+'-'+sha256(stable.encode()).hexdigest()[:8]
        if anchor in anchors:
            anchor += '-' + sha256(min(row['links'].values()).encode()).hexdigest()[:8]
        if anchor in anchors:
            raise ValueError('Duplicate recording '+anchor)
        row['anchor'] = anchor
        anchors.add(anchor)
        if row['kind']=='Tracks':
            tracks[row['album']].append(row)
    used = set()
    for album in (r for r in rows if r['kind']=='Records'):
        apple_id = apple_album(album)
        songs = []
        for song in tracks[album['title']]:
            other = apple_album(song)
            if apple_id and other:
                match = apple_id == other
            else:
                match = album['year'] and album['year']==song['year'] and set(song['artists']).intersection(album['artists'])
            if match:
                songs.append(song)
        if len(songs) < 3:
            continue
        route = RELEASES + slug(album['title']+' '+album['year']) + '/'
        if route in used or any('release' in s for s in songs):
            raise ValueError('Ambiguous album '+route)
        used.add(route)
        for row in [album,*songs]:
            row['release'] = route
        albums.append((album,sorted(songs,key=lambda s:s['title'].casefold())))
    return rows, albums


def artists(credit, origin):
    result = []
    for name in re.split(r', | & ',credit):
        name = name.replace("A Rocket's Intensity", ARTIST)
        if name == '3ichael 7ambert':
            result.append({'@type':'Person','name':name,'@id':origin+'/#michael-lambert'})
        elif name == ARTIST:
            result.append({'@type':'MusicGroup','name':name,'@id':origin+ARI+'#artist'})
        else:
            result.append({'name':name})
    return result


def work_path(row):
    if row['kind'] == 'Records' and row.get('release'):
        return row['release']
    return '/music/listen/' + row['anchor'] + '/'


def recording(row, origin, path):
    track = row['kind']=='Tracks'
    url = origin + work_path(row)
    data = {'@type':'MusicRecording' if track else 'MusicAlbum','name':row['title'],
            'url':url, 'sameAs':list(row['links'].values()),'byArtist':artists(row['credit'], origin)}
    if row['year']:
        data['datePublished'] = row['year']
    if track and row['album']:
        data['inAlbum'] = {'@type':'MusicAlbum','name':row['album']}
        if 'release' in row:
            data['inAlbum']['url'] = origin+row['release']
    return data


def listing_schema(key, origin, about):
    path = ARI if key=='ari' else MUSIC
    rows = [row for row in catalog()[0] if key in row['artists']]
    items = [{'@type':'ListItem','position':n,'item':recording(row,origin,path)} for n,row in enumerate(rows,1)]
    return {'@context':'https://schema.org','@type':'CollectionPage','name':about['name']+' music',
            'url':origin+path,'about':about,'mainEntity':{'@type':'ItemList',
            'numberOfItems':len(items),'itemListElement':items}}


def services(work):
    return ''.join(f'<a href="{escape(url)}" aria-label="{escape(work["title"])} on {escape(site)}">{escape(site)}</a>'
                   for site,url in work['links'].items())


def navigation(parts):
    links = ' / '.join(f'<a href="{url}">{escape(text)}</a>' for text,url in [('Home','/'),('Music',MUSIC),*parts])
    return '<nav aria-label="Breadcrumb">'+links+'</nav>'


def explore_release(album, songs, albums):
    name = album['title']
    series = next((prefix for prefix in (
        'Ancestors (Act ', 'An Orchestral Tribute to ', 'Memorandum in a Cruet',
        'Spread Love Like Wildfire', 'Wet Weathered Wings'
    ) if name.startswith(prefix)), None)
    titles = {s['title'] for s in songs}
    links = []
    for other, tracks in albums:
        if other['release'] == album['release']:
            continue
        shared = sorted(titles.intersection(s['title'] for s in tracks))
        if shared or (series and other['title'].startswith(series)):
            label = f'{other["title"]} ({other["year"]})'
            detail = ' · Also includes “' + escape(shared[0]) + '”' if shared else ''
            links.append(f'<li><a href="{other["release"]}">{escape(label)}</a>{detail}</li>')
    extras = {
        "Mister Mikey's Music Box": [('/books/mister-mikey/', 'Read Mister Mikey · Enough to Carry'),
                                    ('/music/watch/guardians-of-the-waterfall/', 'Watch Guardians of the Waterfall')],
        'Hope and Despair II': [('/books/hope-and-despair-the-cruet/', 'Read Hope and Despair · The Cruet')],
        'Underground Temple': [('/music/watch/moonlit-divide-globaltonic-blast/', 'Watch Moonlit Divide / Globaltonic Blast')],
        'The Paper Arcade': [('https://www.drunkyetistudio.com/soundtracks/', 'Find The Paper Arcade and more Drunk Yeti game soundtracks')],
        "It's A Big Deal (Instrumental) - Single": [('/music/watch/treasure/', 'Watch Treasure')],
    }
    links.extend(f'<li><a href="{url}">{escape(text)}</a></li>' for url,text in extras.get(name, []))
    if not links:
        return ''
    return '<section><h2>Explore related work</h2><ul>' + ''.join(links) + '</ul></section>'


def artist_preview(work):
    rocket = 'ari' in work['artists']
    return {'image': '/assets/media/music-0-640.webp' if rocket else '/assets/media/music-1-640.webp',
            'image_alt': 'A Rocket’s Intensity artist image' if rocket else '3ichael 7ambert artist image'}


def install_recordings(output, page, css, origin, works):
    routes = []
    identity = lambda work: tuple(work[key] for key in ('title', 'credit', 'year', 'album', 'kind'))
    editions = Counter(map(identity, works))
    same_title = Counter((item['title'], item['year'], item['kind']) for item in works)
    kinds = defaultdict(set)
    siblings = defaultdict(list)
    for item in works:
        kinds[item['title'], item['year']].add(item['kind'])
        if item['kind'] == 'Tracks' and item.get('release'):
            siblings[item['release']].append(item)
    for songs in siblings.values():
        songs.sort(key=lambda row: row['title'].casefold())
    for work in works:
        route = work_path(work)
        if route == work.get('release'):
            continue
        name, credit, year, album = (work[key] for key in ('title', 'credit', 'year', 'album'))
        artist_links = [(MUSIC, '3ichael 7ambert'), (ARI, ARTIST)]
        related = [f'<a href="{path}#{work["anchor"]}">{label} catalog</a>'
                   for path, label in artist_links
                   if ('ari' if path == ARI else 'ml') in work['artists']]
        if work.get('release'):
            related.insert(0, f'<a href="{work["release"]}">More tracks from {escape(album)}</a>')
        kind = 'Track' if work['kind'] == 'Tracks' else 'Release'
        # Keep full credits in the page and structured data. Add edition details only
        # where the title and year would otherwise identify multiple recordings.
        display_name = re.sub(r' \(feat\. [^()]+\)', '', name) if len(name) > 65 else name
        label = ARTIST if 'ari' in work['artists'] else ''
        if same_title[name, year, work['kind']] > 1:
            label = album or credit
        if editions[identity(work)] > 1:
            label = ' and '.join(work['links'])
        if len(kinds[name, year]) > 1:
            label = f'{label} · {kind}' if label else kind
        title = ' · '.join(filter(None, [display_name, label, year]))
        description = f'Listen to the {kind.lower()} {name} by {credit}'
        if album and album != name and not album.startswith(name + ' - '):
            description += f' from {album}'
        if year:
            description += f' ({year})'
        description += '. Available on ' + ', '.join(work['links']) + '.'
        if len(description) > 178:
            artist = re.split(r', | & ', credit)[0]
            if artist != credit:
                artist += ' and collaborators'
            description = f'Listen to {display_name} by {artist}'
            if year:
                description += f' ({year})'
            description += '. Find credits and links to ' + ' and '.join(work['links']) + '.'
        metadata = ' · '.join(filter(None, [kind, credit, album if album != name else '', year]))
        for edition in works:
            if edition['kind'] != work['kind'] and identity(edition)[:-1] == identity(work)[:-1]:
                counterpart = 'track' if edition['kind'] == 'Tracks' else 'release'
                related.insert(0, f'<a href="{work_path(edition)}">View the {counterpart} listing</a>')
        trail = []
        more = ''
        if work.get('release'):
            trail = [('Releases', RELEASES), (album, work['release'])]
            songs = siblings[work['release']]
            current = songs.index(work)
            other = [songs[(current + n) % len(songs)] for n in range(1, min(len(songs), 4))]
            links = ''.join(f'<li><a href="{work_path(song)}">{escape(song["title"])}</a></li>' for song in other)
            more = f'<section><h2>Also on {escape(album)}</h2><ul>{links}</ul></section>'
        entity = recording(work, origin, route)
        entity['description'] = description
        schema = {'@context':'https://schema.org', '@graph':[
            entity, breadcrumbs(origin, [('Music', MUSIC), *trail, (name, route)])]}
        page(output, route, title, description,
             navigation(trail) + f'<h1>{escape(name)}</h1><p class="page-intro">{escape(metadata)}</p>'
             f'<h2>Listen to {escape(name)}</h2><div class="listen-links">{services(work)}</div>'
             f'{more}<nav class="page-turn" aria-label="Explore music">{"".join(related)}</nav>',
             css, schema=schema, **artist_preview(work))
        routes.append(route)
    return routes


def install_releases(output,page,css,origin):
    works, albums = catalog()
    years = defaultdict(list)
    routes = [RELEASES, *install_recordings(output, page, css, origin, works)]
    for album, songs in albums:
        route = album['release']
        routes.append(route)
        name = album['title']
        title = escape(name)
        credit = escape(album['credit'])
        year = album['year']
        years[year].append((album, songs))
        links = ' · '.join(f'<a href="{p}#releases">{label}</a>' for p,label in
                           [(ARI,ARTIST),(MUSIC,'3ichael 7ambert')])
        rows = ''.join(
            f'<li id="{s["anchor"]}"><div><strong><a href="{work_path(s)}">{escape(s["title"])}</a></strong>'
            f'<small>{escape(s["credit"])}</small></div><div class="listen-links">{services(s)}</div></li>'
            for s in songs)
        description = (f'Listen to {name} ({year}) by {album["credit"]}. '
                       f'Find individual recordings including “{songs[0]["title"]}” and “{songs[1]["title"]}”.')
        if len(description) > 178:
            description = (f'Listen to {name} ({year}) by {album["credit"]}. '
                           f'Browse {len(songs)} recordings and streaming links.')
        work = recording(album,origin,route)
        work.update({'@id':origin+route+'#release','description':description,
                     'track':[recording(song,origin,route) for song in songs]})
        graph = {'@context':'https://schema.org','@graph':[work,breadcrumbs(origin,
                 [('Music',MUSIC),('Releases',RELEASES),(name,route)])]}
        related = ''
        if name.startswith('Spread Love Like Wildfire'):
            related = '<a href="/books/spread-love-like-wildfire-sheet-music-and-guitar-tablature/">Sheet music &amp; guitar tablature</a>'
        if name.startswith('Memorandum in a Cruet'):
            related = '<a href="/books/memorandum-in-a-cruet/">Read Memorandum in a Cruet</a>'
        page(output,route, name+' ('+year+') · '+(ARTIST if 'Rocket' in album['credit'] else album['credit']),description,
             navigation([('Releases',RELEASES)])+
             f'<p class="eyebrow">{year} · Music</p><h1>{title}</h1><p class="page-intro">{credit}</p>'
             f'<h2>Listen to the release</h2><div class="listen-links">{services(album)}</div>'
             f'<section class="listening release-tracks"><h2>Selected tracks</h2>'
             f'<p>{len(songs)} recordings listed alphabetically</p><ul>{rows}</ul></section>'
             f'{explore_release(album, songs, albums)}'
             f'<nav class="page-turn" aria-label="Explore music"><a href="{RELEASES}#year-{year}">More from {year}</a>'
             f'{related}</nav><p>Artist catalogs · {links}</p>', css, schema=graph, **artist_preview(album))
    year_links = ''.join(f'<a href="#year-{y}">{y}</a>' for y in sorted(years,reverse=True))
    sections = []
    items = []
    for y in sorted(years,reverse=True):
        cards = []
        for album, songs in sorted(years[y],key=lambda pair:pair[0]['title'].casefold()):
            items.append({'@type':'ListItem','position':len(items)+1,'name':album['title'],'url':origin+album['release']})
            cards.append(f'<article class="release-card"><h3><a href="{album["release"]}">{escape(album["title"])}</a></h3>'
                         f'<p>{escape(album["credit"])}</p><small>{len(songs)} tracks listed</small></article>')
        sections.append(f'<section id="year-{y}"><h2>{y}</h2><div class="release-grid">{"".join(cards)}</div></section>')
    page(output,RELEASES,'A Rocket’s Intensity releases by year',
         'Explore A Rocket’s Intensity and 3ichael 7ambert releases by year. Find artist credits, selected tracks and links to streaming services.',
         navigation([])+'<h1>Releases by year</h1>'
         f'<p class="page-intro">Listen by release, or search all recordings by <a href="{ARI}#releases">{ARTIST}</a> '
         'and <a href="/music/#releases">3ichael 7ambert</a>.</p>'
         f'<nav class="book-catalog-nav" aria-label="Release years">{year_links}</nav>'+''.join(sections),css,
         schema={'@context':'https://schema.org','@type':'CollectionPage','url':origin+RELEASES,
                 'name':'Releases by year','mainEntity':{'@type':'ItemList','numberOfItems':len(items),
                 'itemListElement':items},'breadcrumb':breadcrumbs(origin,[('Music',MUSIC),('Releases',RELEASES)])})
    return routes
