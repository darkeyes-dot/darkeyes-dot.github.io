"""Downloads the taxiways and runways of the airports below from OpenStreetMap for flight-tracker.html.

    python update.py            airports that are missing here, or older than 180 days
    python update.py KSDF EHAM  only these, again

To add an airport: its code and position in AIRPORTS. The free servers are often busy: run it again for what is left.
Data (c) OpenStreetMap contributors, ODbL, https://www.openstreetmap.org/copyright
"""
import concurrent.futures, datetime, json, math, pathlib, sys, threading, time, urllib.parse, urllib.request

AIRPORTS = """
BIKF 63.985 -22.6056; CYUL 45.4678 -73.7423; CYVR 49.1939 -123.184; CYYC 51.1188 -114.0099
CYYZ 43.6759 -79.6294; EBBR 50.9014 4.4844; EDDB 52.3617 13.5023; EDDF 50.0267 8.5584; EDDH 53.6304 9.9882
EDDL 51.2895 6.7668; EDDM 48.3538 11.7861; EFHK 60.3184 24.9633; EGCC 53.3494 -2.2795; EGKK 51.1487 -0.1857
EGLC 51.5053 0.0553; EGLL 51.4707 -0.4599; EGPH 55.9501 -3.3723; EGSS 51.885 0.235; EHAM 52.3086 4.7639
EIDW 53.4287 -6.2621; EKCH 55.6179 12.656; ENGM 60.1939 11.1004; EPWA 52.1657 20.9671; ESSA 59.6485 17.9288
FACT -33.974 18.6043; FAOR -26.1401 28.2468; HECA 30.1115 31.3967; HKJK -1.3189 36.9282; KANC 61.1743 -149.9963
KATL 33.6367 -84.4281; KAUS 30.1945 -97.6699; KBNA 36.1245 -86.6782; KBOS 42.362 -71.0079; KBWI 39.1754 -76.6683
KCLE 41.4117 -81.8498; KCLT 35.214 -80.9431; KCVG 39.0488 -84.6678; KDAL 32.8448 -96.8477; KDCA 38.8521 -77.0377
KDEN 39.86 -104.6738; KDFW 32.8968 -97.038; KDTW 42.2138 -83.3538; KEWR 40.6894 -74.1705; KFLL 26.0726 -80.1527
KHOU 29.6453 -95.2768; KIAD 38.9445 -77.4558; KIAH 29.9844 -95.3414; KIND 39.7173 -86.2944
KJFK 40.6394 -73.7793; KLAS 36.0834 -115.1518; KLAX 33.9425 -118.408; KLGA 40.7772 -73.8726
KMCI 39.3017 -94.7139; KMCO 28.4294 -81.309; KMDW 41.786 -87.7524; KMEM 35.0438 -89.9763; KMIA 25.796 -80.2898
KMSP 44.8801 -93.2217; KMSY 29.9934 -90.2647; KOAK 37.7201 -122.2212; KORD 41.9786 -87.9048
KPDX 45.5887 -122.598; KPHL 39.8719 -75.2411; KPHX 33.4353 -112.0059; KPIT 40.4915 -80.2329
KRDU 35.8787 -78.7873; KSAN 32.7336 -117.19; KSDF 38.1706 -85.7351; KSEA 47.4479 -122.3103
KSFO 37.6198 -122.3748; KSJC 37.3625 -121.9292; KSLC 40.7889 -111.9799; KSMF 38.6954 -121.591
KSNA 33.6751 -117.8693; KSTL 38.7487 -90.37; KTPA 27.9755 -82.5332; LEBL 41.2971 2.0785; LEMD 40.4934 -3.5722
LEPA 39.5517 2.7388; LFMN 43.6584 7.2159; LFPG 49.009 2.5541; LFPO 48.7253 2.3594; LGAV 37.9364 23.9445
LHBP 47.4369 19.2556; LIMC 45.6306 8.7281; LIRF 41.8045 12.252; LKPR 50.1009 14.2599; LLBG 32.0114 34.8867
LOWI 47.2602 11.344; LOWW 48.1103 16.5697; LPMA 32.6978 -16.7746; LPPT 38.7813 -9.1359; LSGG 46.2381 6.109
LSZH 47.4581 8.5481; LTFM 41.2749 28.7321; MDPC 18.5671 -68.3646; MMMX 19.4358 -99.0703; MMUN 21.0408 -86.8735
NZAA -37.012 174.7863; NZQN -45.0192 168.7464; OEJN 21.6802 39.1574; OERK 24.9576 46.6988; OMAA 24.441 54.6492
OMDB 25.2498 55.371; OTHH 25.2731 51.6081; PHNL 21.3184 -157.9257; PHOG 20.8963 -156.4318; RCTP 25.0777 121.233
RJAA 35.7686 140.3887; RJBB 34.4273 135.244; RJTT 35.5497 139.787; RKSI 37.4691 126.451; RPLL 14.5086 121.02
SAEZ -34.8222 -58.5358; SBGR -23.4313 -46.47; SCEL -33.393 -70.7858; SKBO 4.7016 -74.1469
SPJC -12.0219 -77.1143; TJSJ 18.4394 -66.0018; TNCM 18.041 -63.1089; UUEE 55.9775 37.3867; VABB 19.0887 72.8679
VHHH 22.3118 113.9149; VIDP 28.5556 77.0952; VOBL 13.1979 77.7063; VTBS 13.6811 100.747; VTSP 8.1132 98.3169
VVTS 10.8188 106.652; WADD -8.7484 115.1671; WIII -6.1256 106.656; WMKK 2.7456 101.71; WSSS 1.3502 103.994
YBBN -27.3842 153.117; YMML -37.6707 144.8379; YPPH -31.9403 115.967; YSSY -33.9461 151.177
ZBAA 40.0773 116.5967; ZGGG 23.3924 113.299; ZSPD 31.1434 121.805
"""
SERVERS = ['https://overpass.private.coffee/api/interpreter', 'https://overpass-api.de/api/interpreter']
TOGETHER, MINUTES = 4, 9            # airports in one request, and how long to keep trying
HERE = pathlib.Path(__file__).parent
places = {a: (float(y), float(x)) for a, y, x in (l.split() for l in AIRPORTS.replace('\n', ';').split(';') if l.strip())}
lock, until = threading.Lock(), time.time() + MINUTES * 60


def box(a):
    y, x = places[a]
    k = 0.07 / math.cos(math.radians(y))
    return y - 0.07, x - k, y + 0.07, x + k


def ask(server, group):
    parts = ''.join('way[aeroway~"^(runway|taxiway|taxilane|parking_position)$"][area!=yes](%.3f,%.3f,%.3f,%.3f);' % box(a) for a in group)
    q = '[out:json][timeout:60];(' + parts + ');out tags geom qt;'
    r = urllib.request.Request(server, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'airport-taxiways/1.0'})
    j = json.loads(urllib.request.urlopen(r, timeout=70).read())
    if j.get('remark') or not j.get('elements'):
        raise OSError(j.get('remark', 'empty'))
    return j['elements']


def pack(ways):                     # [1 for a runway, then millionths of a degree: lat, lng, and the steps from point to point]
    out = []
    for w in ways:
        g, row, y, x = [p for p in w['geometry'] if p], [int(w['tags']['aeroway'] == 'runway')], 0, 0
        for p in g:
            a, b = round(p['lat'] * 1e6), round(p['lon'] * 1e6)
            if len(row) > 1 and a == y and b == x:
                continue
            row += [a - y, b - x]
            y, x = a, b
        if len(row) > 4:
            out.append(row)
    return out


def save(group, ways):
    for a in group:
        s, w, n, e = box(a)
        mine = [v for v in ways if any(p and s <= p['lat'] <= n and w <= p['lon'] <= e for p in v['geometry'])]
        if not any(v['tags']['aeroway'] == 'runway' for v in mine) or not any(v['tags']['aeroway'] == 'taxiway' for v in mine):
            print(a, 'has no runway or taxiway there: check its position', flush=True)
            continue
        (HERE / (a + '.json')).write_text(json.dumps(pack(mine), separators=(',', ':')), encoding='ascii', newline='\n')
        print(a, len(mine), 'ways', flush=True)


def work(server, groups):
    pause = 3
    while time.time() < until:
        with lock:
            if not groups:
                return
            group = groups.pop(0)
        try:
            save(group, ask(server, group))
            pause = 3
        except Exception as e:
            print(server.split('/')[2], ' '.join(group), str(e)[:70], flush=True)
            with lock:
                groups.append(group)
            pause = min(30, pause * 1.5)
        time.sleep(pause)


def main():
    def old(a):
        f = HERE / (a + '.json')
        return not f.exists() or time.time() - f.stat().st_mtime > 180 * 86400
    todo = sorted(a for a in (sys.argv[1:] or places) if sys.argv[1:] or old(a))
    groups = [todo[i:i + TOGETHER] for i in range(0, len(todo), TOGETHER)]
    with concurrent.futures.ThreadPoolExecutor(3) as x:
        list(x.map(lambda s: work(s, groups), [SERVERS[0], SERVERS[0], SERVERS[1]]))
    have = sorted(f.stem for f in HERE.glob('*.json') if f.stem != 'index')
    (HERE / 'index.json').write_text(json.dumps({'source': '(c) OpenStreetMap contributors, ODbL', 'updated': datetime.date.today().isoformat(), 'airports': have}, separators=(',', ':')), encoding='ascii', newline='\n')
    print(len(have), 'airports here,', len(groups) * TOGETHER, 'or fewer left')


if __name__ == '__main__':
    main()
