"""Gets the ATC schedule and the community events for flight-tracker.html. Run every hour by workflows/atc-schedule.yml.

    python atc-schedule.py fetch answers.json         asks the Nex API (https://nex.veyro-group.com/docs), 3 requests. Needs VEYRO_KEY.
    python atc-schedule.py build answers.json old new writes new/days.json and new/b/*.jpg. Needs Pillow, and never sees the key.

"old" is what was published before: its pictures are used again, so each banner is downloaded once.
"""
import datetime as dt
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import sys
import urllib.error
import urllib.request

API = os.environ.get('NEX_API', 'https://nex.veyro-group.com')
BACK, AHEAD = 8, 31                     # days
FORUM = 'https://community.infiniteflight.com/'
AGENT = 'Mozilla/5.0 (compatible; atc-schedule)'
BIGGEST = 15_000_000                    # bytes of a banner


def ask(path, key):
    request = urllib.request.Request(API + path, headers={'Authorization': 'Bearer ' + key, 'Accept': 'application/json', 'User-Agent': AGENT})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def fetch(out):
    key = os.environ.get('VEYRO_KEY', '').strip()
    if not key:
        sys.exit('The repository secret VEYRO_KEY is missing or empty.')
    today = dt.datetime.now(dt.timezone.utc).date()
    span = '..'.join((today + dt.timedelta(d)).strftime('%d-%m-%Y') for d in (-BACK, AHEAD))
    try:
        token = ask('/token', key)['token']
        answers = {'schedule': ask('/atc-schedule?date_range=' + span, token), 'events': ask('/events?date_range=' + span, token)}
    except urllib.error.HTTPError as e:
        text = e.read(300).decode('utf-8', 'replace')
        if e.code in (400, 401, 403):   # won't get better by itself
            sys.exit(f'The API refused: {e.code} {text}')
        print(f'::warning::No answer this time: {e.code} {text}')
        return
    except (OSError, ValueError, KeyError) as e:
        print(f'::warning::No answer this time: {type(e).__name__} {e}')
        return
    pathlib.Path(out).write_text(json.dumps(answers), encoding='utf-8')
    print(answers['schedule'].get('count'), 'days,', answers['events'].get('count'), 'events')


def day_of(text):
    return dt.datetime.strptime(text.strip(), '%d-%m-%Y').date()


def topic(url):
    """The number of a forum topic: its links can differ in the rest."""
    m = re.match(re.escape(FORUM) + r't/(?:[^/?#]+/)?(\d+)', url or '')
    return m.group(1) if m else url


def route_of(text):
    """'VIDP-VEBS' or 'VIDP (Delhi) - VEBS (Bhubaneswar)'"""
    return re.findall(r'\b[A-Z][A-Z0-9]{3}\b', re.sub(r'\([^)]*\)', ' ', text or ''))[:4]


def airports_of(text, names):
    """'VIDP (Delhi), VECC (Kolkata)'. Other words in the text, such as an event's name, are left out."""
    found = []
    for code, name in re.findall(r'(?:^|[,;/\n])\s*([A-Z][A-Z0-9]{3})\s*(?:\(([^)]*)\)?)?\s*(?=$|[,;/\n])', text or ''):
        if code not in found:
            found.append(code)
        if name and name.strip().lower() != 'unknown':
            names[code] = name.strip()[:60]
    return sorted(found)


def event_of(date, e):
    m = re.fullmatch(r'\s*(\d\d?):(\d\d)\s*-\s*(\d\d?):(\d\d)\s*', e.get('time-range') or '')
    ident, url = str(e.get('event-id') or ''), e.get('event-ifc') or ''
    if not m or not re.fullmatch(r'[\w-]{1,20}', ident) or not url.startswith(FORUM):
        return None
    h1, m1, h2, m2 = map(int, m.groups())
    zero = dt.datetime.combine(day_of(date), dt.time())
    start, end = zero + dt.timedelta(hours=h1, minutes=m1), zero + dt.timedelta(hours=h2, minutes=m2)
    if end <= start:
        end += dt.timedelta(days=1)     # past midnight
    return {'id': ident, 'title': str(e.get('event-title') or '')[:160], 'url': url, 'by': str(e.get('organiser-ifc') or '')[:60],
            'start': start.isoformat() + 'Z', 'end': end.isoformat() + 'Z'}


def small_picture(url, to):
    """A small copy: the page shows it blurred, in a strip."""
    from PIL import Image
    if not url.startswith('https://'):
        raise ValueError('not https')
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': AGENT}), timeout=20) as answer:
        data = answer.read(BIGGEST + 1)
    if len(data) > BIGGEST:
        raise ValueError('too big')
    Image.MAX_IMAGE_PIXELS = 60_000_000
    picture = Image.open(io.BytesIO(data), formats=('PNG', 'JPEG', 'WEBP', 'GIF', 'AVIF'))
    picture.draft('RGB', (800, 800))
    picture = picture.convert('RGBA')
    picture.thumbnail((400, 400))
    flat = Image.new('RGB', picture.size, (50, 50, 50))
    flat.paste(picture, mask=picture.getchannel('A'))
    flat.save(to, 'JPEG', quality=72, optimize=True)


def build(source, old, new):
    if not pathlib.Path(source).exists():
        print('Nothing new.')
        return
    answers = json.loads(pathlib.Path(source).read_text(encoding='utf-8'))
    old, new = pathlib.Path(old), pathlib.Path(new)
    (new / 'b').mkdir(parents=True, exist_ok=True)

    events = {}
    for group in answers['events'].get('dates') or []:
        for raw in group.get('events') or []:
            e = event_of(group['date'], raw)
            if not e:
                print('::warning::Left out an event with unusable data:', str(raw.get('event-id'))[:40])
                continue
            events[e['id']] = e
            banner = raw.get('event-banner') or ''
            if not banner:
                continue
            name = e['id'] + '-' + hashlib.sha256(banner.encode()).hexdigest()[:8] + '.jpg'
            try:
                if (old / 'b' / name).exists():
                    shutil.copy(old / 'b' / name, new / 'b' / name)
                else:
                    small_picture(banner, new / 'b' / name)
                e['pic'] = name
            except Exception as x:      # any picture can be missing or broken: the event is shown without it
                print('No banner for', e['id'], type(x).__name__, str(x)[:120])

    days, names = {}, {}
    for s in answers['schedule'].get('schedules') or []:
        plan = s.get('schedule') or {}
        linked = {topic(u) for u in re.findall(r'https://[^\s,)>"]+', plan.get('events') or '')}
        ids = [e['id'] for e in events.values() if topic(e['url']) in linked]
        for i in ids:
            events[i]['star'] = True
        days[day_of(s['date']).isoformat()] = {'route': route_of(plan.get('featured-route')), 'more': airports_of(plan.get('additional-airports'), names), 'events': ids}

    result = {'days': dict(sorted(days.items())), 'names': dict(sorted(names.items())), 'events': sorted(events.values(), key=lambda e: (e['start'], e['id']))}
    (new / 'days.json').write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(len(days), 'days,', len(events), 'events,', sum('star' in e for e in events.values()), 'featured,', sum('pic' in e for e in events.values()), 'banners')


if __name__ == '__main__':
    {'fetch': fetch, 'build': build}[sys.argv[1]](*sys.argv[2:])
