"""Editorial notes for titles with only retailer metadata and reading links."""
import json

NOTES = {
    'devotion': 'Read Devotion by 3ichael 7ambert. The opening, The Girl I Never Had, looks back at the people we remember and the reasons they stay with us.',
    'the-book-of-life': 'A spiral notebook sits among photographs. Turn its pages to follow handwritten notes, sketches and collage in The Book of Life.',
    'memorandum-in-a-cruet-the-forbidden-chronicles': 'Find The Forbidden Chronicles in the Memorandum in a Cruet poetry series and explore the original collection, deluxe edition and Tears of Resilience.',
    'memorandum-in-a-cruet-tears-of-resilience': 'Explore Tears of Resilience, a volume of poetry in the Memorandum in a Cruet series, alongside the original poems and The Forbidden Chronicles.',
    'carmen-melatonin': 'Unplugged headphones play an impossible fourth note as Carmen faces an invitation to perform unfinished music. Read The City That Kept Her Voice online.',
    'mister-mikey': 'Follow Mister Mikey through a city of wet streets, shop windows and crowded trains in Enough to Carry, a graphic novel drawn in black and white.',
    'deadsexymikey-portraits': 'Browse the portrait photography collected under DeadSexyMikey. Open the online edition to see the portraits individually or in facing pairs.',
    'water-and-its-reflections': 'From moving water to still reflections, this photographic study follows the way a changing surface breaks up the light.',
    'between-places': 'A photographic journey through crossings and the spaces between destinations. Browse Between Places one photograph at a time.',
    'earth-in-detail': 'Look closely at the edges, repeating forms and natural geometry of crystals and minerals in Michael Lambert’s Earth in Detail.',
    'small-worlds': 'Close-range photographs reveal the patterns of small living things. Use the zoom control to explore the details in Small Worlds.',
    'where-the-light-falls': 'Walk through forests and along paths toward open skies in Where the Light Falls, a collection of landscape photography by 3ichael 7ambert.',
    'inside-the-bloom': 'Explore the shape, color and arrangement of petals at close range in Inside the Bloom, a photographic study of flowers.',
    'beyond-the-surface': 'Explore texture and experimental techniques in Beyond the Surface, a collection of mixed-media artwork by Michael Lambert.',
    'marks-that-speak': 'Browse Marks That Speak, a portfolio of lettering, logo design and the graphic marks behind visual identities.',
    'pattern-and-pulse': 'See how surface, color and repetition shape the abstract artwork in Pattern & Pulse. Open the book to compare neighboring compositions.',
    'pixels-at-play': 'Browse sprites, game artwork and the design of playable worlds in Pixels at Play, a visual portfolio by 3ichael 7ambert.',
}

PHOTO_NOTES = {
    'the-early-years-the-early-works': 'Find the early work in Michael Lambert’s photography series and compare editions of this retrospective.',
    'geology': 'Explore rock formations, textures and the shapes of stone in this collection of geological photographs.',
    'nature': 'View the natural world through Michael Lambert’s photography, with individual photographs and two-page spreads.',
    'landscapes': 'Browse landscapes from Michael Lambert’s photography archive and zoom in to explore the details of each view.',
    '2k11': 'Look back at the 2011 volume of the photography series, then continue into the following year with 2k12.',
    '2k12': 'Explore the 2012 collection from the series and revisit the previous year in the companion volume, 2k11.',
    'night-at-the-museum': 'Take a photographic tour of museum exhibits in the 151-page online edition of Night at the Museum.',
    'urban': 'Explore city scenes and the details of the built environment in the Urban collection from Michael Lambert.',
    'aquamarine': 'See goldfish, shrimp and other aquatic subjects up close against brilliant blues and dark aquarium backgrounds.',
    'birds': 'Look through the bird photographs in this volume of the series. Zoom in to study plumage and pose.',
    'herpetology': 'Explore photographs of reptiles and amphibians collected in the Herpetology volume by 3ichael 7ambert.',
    'bacca-beyond': 'See fruit at close range, from the texture of lemon peel to the changing colors of ripening tomatoes.',
    'macrocosm': 'A drop of water on a blade of grass is one of the small details that fill these close-up studies of plants.',
    'botanical': 'Browse botanical photography in the series, with close views of plants and a companion collection of flower studies.',
    'insection': 'Get close to the insects among the flowers in this volume, with detailed views of bees, flies and other visitors.',
}


def enrich(root, books):
    comics = json.loads((root/'data/comic-details.json').read_text(encoding='utf8'))
    for slug, book in books.items():
        reader = book.get('reader', {})
        if slug in comics:
            work = comics[slug]
            book['credit'] = work.get('creator', '3ichael 7ambert')
            book['title'] = work['title']
            book['description'] = work['summary']
            book['related'] = ('https://www.drunkyetistudio.com/comics/' + reader['id'] + '/', 'Explore the comic at Drunk Yeti Studio')
        elif 'start' in reader:
            book['description'] = (f'{book["title"]}. Open the 792-page art collection at page {reader["start"]} '
                                   'and use the volume menu to explore all six sections.')
        elif not book['description'] and slug.startswith('plastic-photography-'):
            note = PHOTO_NOTES.get(slug.removeprefix('plastic-photography-'))
            if note:
                book['description'] = book['title'] + '. ' + note
        elif not book['description'] and slug in NOTES:
            book['description'] = NOTES[slug]
    for one, two in [('plastic-photography-botanical','inside-the-bloom'),
                     ('plastic-photography-2k11','plastic-photography-2k12'),
                     ('the-artwork-of-3ichael-7ambert','the-artwork-of-3ichael-7ambert-the-complete-collection')]:
        for left, right in [(one, two), (two, one)]:
            books[left].setdefault('related', ('/books/'+right+'/', books[right]['title']))


def breadcrumbs(origin, parts):
    return {'@type':'BreadcrumbList', 'itemListElement':[
        {'@type':'ListItem','position':i, 'name':label, 'item':origin+path}
        for i,(label,path) in enumerate([('Home','/'),*parts],1)]}


def catalog_schema(ordered, origin, title, description):
    entries = [{'@type':'ListItem', 'position':i, 'name':book['title'],
                'url':origin+'/books/'+book['slug']+'/'} for i,book in enumerate(ordered,1)]
    return {'@context':'https://schema.org', '@type':'CollectionPage', 'url':origin+'/books/',
            'name':title,'description':description,'mainEntity':{'@type':'ItemList',
            'numberOfItems':len(entries),'itemListElement':entries}}


def book_schema(book, entity, origin, route, author_id):
    entity.pop('@context',None)
    entity.update({'@id':origin+route+'#book','mainEntityOfPage':origin+route,'inLanguage':'en'})
    if book.get('credit') == 'Matt Mateo VII':
        entity['author'] = {'@type':'Person', 'name':book['credit']}
        entity['publisher'] = {'@type':'Organization','name':'Drunk Yeti','url':'https://www.drunkyetistudio.com/'}
    else:
        entity['author'].update({'@id':author_id,'alternateName':'3ichael 7ambert','url':origin+'/'})
    reader = book.get('reader')
    if reader:
        base = 'https://www.drunkyetistudio.com/comics' if reader.get('studio') else origin
        target = base+'/reader/?book='+reader['id']
        if 'start' in reader:
            target += '&page=' + str(reader['start'])
            entity['isPartOf'] = {'@type':'Book','name':reader['title'],
                                  'url':origin+'/books/the-artwork-of-3ichael-7ambert/'}
        else:
            entity['isAccessibleForFree'] = True
        entity['potentialAction'] = {'@type':'ReadAction','target':target}
        if reader.get('studio'):
            entity['sameAs'] = [base+'/'+reader['id']+'/']
    return {'@context':'https://schema.org', '@graph':[
        entity, breadcrumbs(origin,[('Books','/books/'), (book['title'],route)])]}
