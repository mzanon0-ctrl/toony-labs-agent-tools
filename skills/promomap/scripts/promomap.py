#!/usr/bin/env python3
"""PROMOMAP offline reference: validate supplied map, HTML snapshots, and aggregate imports.
No network, collection, renderer execution, production authorization or deployment.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

KEY = ('promo_id', 'page_id', 'slot', 'product_id', 'locale')
METRICS = ('impressions', 'clicks', 'attributed_orders', 'net_sales_minor', 'approved_commission_minor')
SLOTS = {'slot_article_post_sources', 'slot_product_related_promo'}
ROW_KEYS = set(KEY) | {'relation', 'placement_url', 'target_url', 'disclosure', 'link_rel'}
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def object_keys(obj, keys, label):
    require(isinstance(obj, dict) and set(obj) == set(keys), f'{label}: unexpected or missing fields')


def nonempty(x):
    return isinstance(x, str) and bool(x.strip())


def key(row):
    return tuple(row[k] for k in KEY)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(path):
    def pairs(xs):
        d = {}
        for k, v in xs:
            require(k not in d, f'duplicate JSON key: {k}')
            d[k] = v
        return d
    raw = Path(path).read_bytes()
    return json.loads(raw, object_pairs_hook=pairs), digest(raw)


def utc(value):
    require(nonempty(value), 'timestamp missing')
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(dt.tzinfo is not None and dt.utcoffset() == timedelta(0), 'timestamp must have explicit UTC offset')
    return dt


def url(value, *, slot=None):
    require(nonempty(value) and not re.search(r'[\s\\\x00-\x1f]', value), 'invalid URL')
    p = urlsplit(value)
    require(p.scheme == 'https' and p.hostname is not None and p.username is None and p.password is None,
            'URL must be HTTPS without credentials')
    require(p.port in (None, 443), 'unexpected HTTPS port')
    require(not p.query and p.fragment == (slot or ''), 'unexpected query or fragment')
    require(p.path.startswith('/'), 'canonical path required')
    return p


def origin(value):
    p = urlsplit(value)
    return f'{p.scheme}://{p.netloc}'


def check_map(m):
    object_keys(m, {'schema', 'revision', 'verified_at', 'placements'}, 'map')
    require(m['schema'] == 'synapse.promomap/1', 'unsupported map schema')
    require(type(m['revision']) is int and m['revision'] > 0, 'positive integer revision required')
    utc(m['verified_at'])
    require(isinstance(m['placements'], list), 'placements must be an array')
    seen_page_locale, seen_url, logical, promo_identity = set(), set(), {}, {}
    for r in m['placements']:
        object_keys(r, ROW_KEYS, 'placement')
        for k in KEY + ('disclosure',):
            require(nonempty(r[k]), f'empty {k}')
        require(re.fullmatch(r'[a-z]{2,3}(?:-[a-z0-9]{2,8})*', r['locale']) is not None, 'invalid locale')
        require(r['slot'] in SLOTS, 'unknown slot')
        require(r['relation'] == 'housePromotion', 'only housePromotion is supported in v1')
        url(r['placement_url'], slot=r['slot']); url(r['target_url'])
        rel = r['link_rel']
        require(isinstance(rel, list) and all(isinstance(t, str) and re.fullmatch(r'[a-z][a-z0-9-]*', t) for t in rel), 'invalid rel token')
        require('sponsored' in rel and len(rel) == len(set(rel)), 'sponsored token required; no duplicates')
        pair = (r['page_id'], r['locale'])
        require(pair not in seen_page_locale and r['placement_url'] not in seen_url, 'duplicate page/locale or placement URL')
        seen_page_locale.add(pair); seen_url.add(r['placement_url'])
        ident = (r['slot'], r['promo_id'], r['product_id'])
        require(logical.setdefault(r['page_id'], ident) == ident, 'mixed localized selection for logical page')
        require(promo_identity.setdefault(r['promo_id'], (r['page_id'], r['slot'], r['product_id'])) == (r['page_id'], r['slot'], r['product_id']), 'promo ID reused for different identity')
    return m


class PageParser(HTMLParser):
    """Narrow parser for well-formed static card HTML; not a browser or layout test."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.langs = []
        self.canonicals = []
        self.cards = []
        self.card = None
        self.start_depth = None
        self.errors = []
        self.unavailable = []
        self.ornament = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        parent = self.stack[-1] if self.stack else None
        hidden = 'hidden' in a or 'inert' in a or tag == 'template'
        masked = (a.get('aria-hidden') or '').strip().lower() == 'true'
        if tag == 'html': self.langs.append(a.get('lang', '').lower())
        if tag == 'link' and 'canonical' in (a.get('rel') or '').lower().split():
            self.canonicals.append(a.get('href'))
        if 'data-promo-id' in a:
            if tag != 'aside' or self.card is not None:
                self.errors.append('unexpected or nested promotion identity')
            else:
                self.card = {'id': a.get('data-promo-id'), 'product': a.get('data-product-id'),
                             'slot': a.get('id'), 'summary': '', 'details': 0, 'summaries': 0, 'links': [], 'unsafe': []}
                self.start_depth = len(self.stack)
                if any(self.unavailable): self.card['unsafe'].append('hidden ancestor')
        if self.card is not None:
            c = self.card
            if self.ornament is not None:
                c['unsafe'].append('nested content inside hidden ornament')
            if len(a) != len(attrs): c['unsafe'].append('duplicate attribute')
            if tag in {'script', 'iframe', 'object', 'embed', 'form'} or any(k.lower().startswith('on') for k in a):
                c['unsafe'].append('active content in card')
            # Only a plain, non-interactive symbol may be hidden from assistive technology.
            if hidden:
                c['unsafe'].append('hidden attribute')
            elif masked:
                if tag in {'span', 'b'} and set(a) <= {'class', 'aria-hidden'}:
                    self.ornament = (len(self.stack), [])
                else:
                    c['unsafe'].append('hidden attribute')
            if tag == 'details':
                c['details'] += 1
                if parent != 'aside': c['unsafe'].append('details not direct child of aside')
            if tag == 'summary':
                c['summaries'] += 1
                if parent != 'details': c['unsafe'].append('summary not direct child of details')
            if tag == 'a':
                c['links'].append({'href': a.get('href'), 'rel': re.split(r'[\s,]+', (a.get('rel') or '').strip().lower())})
                if 'details' not in self.stack[self.start_depth:] or 'summary' in self.stack[self.start_depth:]:
                    c['unsafe'].append('CTA not in disclosure content')
        if tag not in VOID:
            self.stack.append(tag)
            self.unavailable.append(hidden or masked)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID: self.handle_endtag(tag)

    def handle_data(self, data):
        if self.ornament is not None:
            self.ornament[1].append(data)
        elif self.card is not None and 'summary' in self.stack[self.start_depth:]:
            self.card['summary'] += data + ' '

    def handle_endtag(self, tag):
        if tag in VOID or tag not in self.stack: return
        idx = len(self.stack) - 1 - self.stack[::-1].index(tag)
        if self.ornament is not None and idx <= self.ornament[0]:
            if idx != self.ornament[0] or ''.join(self.ornament[1]).strip() not in {'+', '−', '×', '/', '→'}:
                self.errors.append('hidden attribute')
            self.ornament = None
        if self.card is not None and idx <= self.start_depth:
            if tag != 'aside' or idx != self.start_depth:
                self.errors.append('promotion closed by unexpected parent')
            else:
                self.cards.append(self.card)
            self.card = None; self.start_depth = None
        del self.stack[idx:]
        del self.unavailable[idx:]


def inspect(html, row, badge):
    p = PageParser(); p.feed(html); p.close()
    errors = p.errors[:]
    if p.langs != [row['locale']]: errors.append('HTML locale mismatch')
    if p.canonicals != [row['placement_url'].split('#')[0]]: errors.append('canonical mismatch')
    if len(p.cards) != 1 or p.card is not None:
        errors.append('expected exactly one complete identified promotion')
        return errors
    c = p.cards[0]
    if (c['id'], c['product'], c['slot']) != (row['promo_id'], row['product_id'], row['slot']): errors.append('identity mismatch')
    s = ' '.join(c['summary'].split())
    if c['details'] != 1 or c['summaries'] != 1 or badge not in s or row['disclosure'] not in s:
        errors.append('disclosure or control mismatch')
    if not c['links'] or any(a['href'] != row['target_url'] for a in c['links']): errors.append('wrong or missing destination')
    if any('sponsored' not in a['rel'] for a in c['links']): errors.append('missing rel=sponsored')
    if any(set(a['rel']) != set(row['link_rel']) for a in c['links']): errors.append('link rel/map mismatch')
    errors.extend(c['unsafe'])
    return errors


def audit(m, sha, observations_path):
    check_map(m)
    o, _ = read_json(observations_path)
    object_keys(o, {'schema','data_class','map_sha256','page_origins','catalogue_origins','catalogue','records'}, 'observations')
    require(o['schema'] == 'synapse.promomap.observations/1', 'unsupported observation schema')
    require(o['data_class'] in ('synthetic','native_readback'), 'observation data class required')
    require(o['map_sha256'] == sha, 'observation map digest mismatch')
    for label in ('page_origins', 'catalogue_origins'):
        require(isinstance(o[label], list) and all(isinstance(s, str) and re.fullmatch(r'https://[A-Za-z0-9.-]+(?::443)?', s) for s in o[label]), f'invalid {label}')
    require(isinstance(o['catalogue'], dict) and isinstance(o['records'], list), 'invalid catalogue or observation records')
    expected = {r['placement_url']: r for r in m['placements']}
    seen = set(); results = []
    root = Path(observations_path).resolve().parent
    for v in o['records']:
        object_keys(v, {'placement_url','html_file','sha256','badge'}, 'HTML observation')
        address = v['placement_url']
        require(address in expected and address not in seen, 'unexpected or duplicate observation')
        seen.add(address); r = expected[address]
        require(nonempty(v['badge']) and nonempty(v['html_file']), 'empty badge or file')
        f = (root / v['html_file']).resolve()
        require(not Path(v['html_file']).is_absolute() and f.is_relative_to(root), 'observation file escapes its directory')
        data = f.read_bytes()
        require(digest(data) == v['sha256'], 'HTML snapshot digest mismatch')
        errors = []
        if origin(address) not in o['page_origins']: errors.append('unexpected page origin')
        if origin(r['target_url']) not in o['catalogue_origins']: errors.append('unexpected catalogue origin')
        dest = o['catalogue'].get(r['product_id'], {})
        if not isinstance(dest, dict) or dest.get(r['locale']) != r['target_url']: errors.append('catalogue/locale target mismatch')
        errors.extend(inspect(data.decode('utf-8'), r, v['badge']))
        results.append({'placement_url': address, 'errors': errors})
    for address in sorted(set(expected)-seen): results.append({'placement_url':address,'errors':['missing HTML observation']})
    return {'scope':'supplied_snapshot_audit_not_live_verification','data_class':o['data_class'],'map_sha256':sha,
            'rows':len(expected),'passed':sum(not r['errors'] for r in results),'records':results}


def inventory(m, sha):
    check_map(m)
    rows = m['placements']
    return {'scope':'declared_map_inventory_not_traffic_or_live_validation','map_sha256':sha,'revision':m['revision'],
            'logical_placements':len({r['page_id'] for r in rows}),'localized_placements':len(rows),
            'products':len({r['product_id'] for r in rows}),'by_locale':dict(sorted(Counter(r['locale'] for r in rows).items())),
            'by_slot':dict(sorted(Counter(r['slot'] for r in rows).items())),
            'declared_sponsored_rows':sum('sponsored' in r['link_rel'] for r in rows),
            'eligible_page_coverage':None,'impressions':None,'clicks':None,'attributed_sales':None}


def measure(m, sha, data):
    check_map(m)
    object_keys(data, {'schema','data_class','map_sha256','window_start','window_end','source','method','basis','window_membership_attested','rows'}, 'measurement')
    require(data['schema']=='synapse.promo-measurement/1','unsupported measurement schema')
    require(data['data_class'] in ('synthetic','approved_aggregate'),'data class required')
    require(data['map_sha256']==sha,'measurement map digest mismatch')
    require(utc(data['window_start']) < utc(data['window_end']), 'invalid reporting window')
    require(data['window_membership_attested'] is True and nonempty(data['source']) and nonempty(data['method']), 'missing provenance/continuity attestation')
    require(data['basis'] in ('qualified_same_cohort','aggregate_counts_only'), 'unknown measurement basis')
    require(isinstance(data['rows'],list),'measurement rows must be array')
    expected={key(r):r for r in m['placements']}; supplied={}
    for r in data['rows']:
        object_keys(r, set(KEY)|set(METRICS)|{'currency'}, 'measurement row')
        for k in KEY: require(nonempty(r[k]),f'missing measurement {k}')
        k=key(r); require(k in expected and k not in supplied, 'unknown or duplicate measurement identity')
        for v in METRICS:
            n=r[v]
            require(n is None or (type(n) is int and (v not in METRICS[:3] or n >= 0)), f'invalid metric {v}')
        c=r['currency']; require(c is None or (isinstance(c,str) and re.fullmatch(r'[A-Z]{3}',c)), 'invalid currency')
        if any(r[v] is not None for v in METRICS[3:]): require(c is not None,'currency required for money')
        supplied[k]=r
    result=[]
    for k in expected:
        r=supplied.get(k, {**dict(zip(KEY,k)),**{v:None for v in METRICS},'currency':None})
        ratio=None
        if data['basis']=='qualified_same_cohort' and r['impressions'] is not None and r['impressions']>0 and r['clicks'] is not None:
            ratio=round(100*r['clicks']/r['impressions'],4)
        result.append({**r,'import_present':k in supplied,'click_events_per_100_impressions':ratio})
    return {'scope':'private_aggregate_import_not_independent_attribution_or_privacy_verification',
            'data_class':data['data_class'],'map_sha256':sha,'window_start':data['window_start'],'window_end':data['window_end'],
            'source':data['source'],'method':data['method'],'basis':data['basis'],'rows':result,
            'coverage':{v:{'known':sum(r[v] is not None for r in result),'placements':len(result)} for v in METRICS},
            'note':'Null is not zero. Do not infer human views from inventory, or causality from rotation. No money or heterogeneous cohorts pooled.'}


def main():
    ap=argparse.ArgumentParser(description=__doc__); sub=ap.add_subparsers(dest='command',required=True)
    for cmd in ('audit','inventory','measure'):
        p=sub.add_parser(cmd); p.add_argument('map',type=Path)
        if cmd!='inventory': p.add_argument('input',type=Path)
    a=ap.parse_args()
    try:
        m,sha=read_json(a.map)
        if a.command=='audit': result=audit(m,sha,a.input); status=0 if result['passed']==result['rows'] else 2
        elif a.command=='inventory': result=inventory(m,sha); status=0
        else: d,_=read_json(a.input); result=measure(m,sha,d); status=0
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)); return status
    except (ValueError,TypeError,KeyError,OSError,UnicodeError,OverflowError) as e:
        print(json.dumps({'status':'HOLD','error':str(e)},ensure_ascii=False),file=sys.stderr); return 2


if __name__=='__main__': raise SystemExit(main())
