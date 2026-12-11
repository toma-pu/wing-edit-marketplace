#!/usr/bin/env python3
"""過去の Premiere プロジェクト(.prproj)をひな形にして、新しい動画のプロジェクトを作る道具。

  analyze <template.prproj> <out_dir>        … タイムライン・テロップ・効果音・速度などを書き出す（カルテの材料）
  apply   <template.prproj> <plan.json> <out.prproj> … plan.json のとおりに差し替えた新しい .prproj を作る

plan.json（時間はすべて「フレーム数」。fps はシーケンスのもの）:
{
  "sequence_name": "【03-2】朝の習慣",
  "total_frames": 1288,
  "relink_dir": "/Users/xxx/.../リンク素材",          # 全メディアの参照先（ファイル名はそのまま）
  "media_swap": [{"old_name": "OLD_CLIP.MP4", "new_file": "NEW_CLIP.MP4",
                  "duration_frames": 4624, "timecode": "17:43:05;11"}],
  "items": [                                            # 残すクリップ。書かれていないクリップは消える
    {"track": "V1", "index": 3, "t0": 0, "t1": 40, "src_in_sec": 28.04, "speed": 1.2},   # リンクされた音声も一緒に動く
    {"track": "V4", "index": 2, "t0": 40, "t1": 102, "texts": ["正直\\rむずかしくないです"]},
    {"track": "A2", "index": 0, "t0": 0, "keep_length": true},
    {"track": "V7", "index": 0, "shift": -20}            # 長さはそのまま、位置だけずらす
  ],
  "keep_tracks": ["V9"]                                 # 中身をそのまま全尺に伸ばすトラック（ロゴ・ガイドなど）
}
テキストの改行は \\r。texts の順番はクリップ内のテキストレイヤーの順（analyze の出力どおり）。
null を入れたテキストは変えない。
"""
import sys, json, gzip, base64, uuid, re, ntpath, struct, copy
import xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fbtext import find_text, set_text

TICKS = 254016000000
ZW = '​'

def load(path):
    raw = Path(path).read_bytes()
    try: raw = gzip.decompress(raw)
    except OSError: pass
    return ET.fromstring(raw.decode('utf-8'))

class Proj:
    def __init__(self, root):
        self.r = root
        self.byid = {e.attrib['ObjectID']: e for e in root if 'ObjectID' in e.attrib}
        self.byuid = {e.attrib['ObjectUID']: e for e in root if 'ObjectUID' in e.attrib}
        self.seq = [e for e in self.byuid.values() if e.tag == 'Sequence'][0]
        gs = [self.ref(tg.find('Second')) for tg in self.seq.findall('.//TrackGroups/TrackGroup')]
        gs = [g for g in gs if g is not None]
        self.V = [self.ref(t) for t in gs[0].findall('.//Tracks/Track')]
        self.A = [self.ref(t) for t in gs[1].findall('.//Tracks/Track')]
        # frame duration from sequence video settings
        fr = None
        for e in self.r.iter('FrameRate'):
            fr = int(e.text); break
        self.F = self._seq_frame()
    def _seq_frame(self):
        # VideoTrackGroup FrameRate
        g = self.ref(self.seq.findall('.//TrackGroups/TrackGroup')[0].find('Second'))
        fr = g.findtext('.//FrameRate')
        return int(fr) if fr else 8475667200
    def ref(self, e):
        if e is None: return None
        if 'ObjectRef' in e.attrib: return self.byid.get(e.attrib['ObjectRef'])
        if 'ObjectURef' in e.attrib: return self.byuid.get(e.attrib['ObjectURef'])
    def track(self, name):
        return (self.V if name[0] == 'V' else self.A)[int(name[1:]) - 1]
    def items(self, trk):
        return [self.ref(x) for x in trk.findall('.//ClipItems/TrackItems/TrackItem')]
    def span(self, it):
        return int(it.findtext('./ClipTrackItem/TrackItem/Start') or 0), int(it.findtext('./ClipTrackItem/TrackItem/End'))
    def clip(self, it):
        return self.ref(self.ref(it.find('.//SubClip')).find('Clip'))
    def components(self, it):
        ch = self.ref(it.find('.//ComponentOwner/Components'))
        out = []
        if ch is None: return out
        for c in ch.iter('Component'):
            comp = self.ref(c)
            if comp is not None:
                out.append((comp.findtext('.//DisplayName') or comp.findtext('.//MatchName') or comp.tag, comp))
        return out
    def params(self, comp):
        out = []
        for p in comp.findall('.//Params/Param'):
            pe = self.ref(p)
            if pe is not None: out.append(pe)
        return out
    def text_params(self, it):
        res = []
        for d, comp in self.components(it):
            for pe in self.params(comp):
                if pe.findtext('Name') == 'ソーステキスト' and pe.find('StartKeyframeValue') is not None and pe.find('StartKeyframeValue').text:
                    res.append((comp, pe))
        return res
    def media_name(self, it):
        sc = self.ref(it.find('.//SubClip'))
        return sc.findtext('Name') if sc is not None else None

def blob_of(pe): return base64.b64decode(pe.find('StartKeyframeValue').text)

# ---------------------------------------------------------------- analyze
def analyze(tpl, outdir):
    P = Proj(load(tpl)); F = P.F
    out = {'frame_ticks': F, 'fps': round(TICKS / F, 3), 'tracks': {}}
    lines = [f'# プロジェクト分析: {Path(tpl).name}', f'fps={out["fps"]}', '']
    for kind, trs in (('V', P.V), ('A', P.A)):
        for i, t in enumerate(trs):
            name = f'{kind}{i+1}'
            muted = t.findtext('.//IsMuted') == 'true'
            arr = []
            for k, it in enumerate(P.items(t)):
                s, e = P.span(it); cc = P.clip(it); c = cc.find('Clip') if cc is not None else None
                if c is None: c = ET.Element('x')   # ネストしたシーケンス等: 速度・開始点は不明として扱う
                rec = {'index': k, 't0': round(s / F), 't1': round(e / F), 'sec': [round(s / TICKS, 2), round(e / TICKS, 2)],
                       'name': P.media_name(it), 'speed': float(c.findtext('PlaybackSpeed') or 1),
                       'in_sec': round(int(c.findtext('InPoint') or 0) / TICKS, 2),
                       'effects': [d for d, _ in P.components(it)], 'texts': []}
                for comp, pe in P.text_params(it):
                    b = blob_of(pe); ft = find_text(b)
                    fonts = sorted(set(m.decode() for m in re.findall(rb'[A-Z][A-Za-z0-9]+-[A-Za-z0-9-]+', b)))
                    rec['texts'].append({'text': ft[3] if ft else None, 'fonts': fonts, 'bytes': len(b),
                                         'resizable': resizable(P, b)})
                arr.append(rec)
            out['tracks'][name] = {'muted': muted, 'items': arr}
            lines.append(f'## {name}{"（非表示）" if muted else ""}  {len(arr)}クリップ')
            for r in arr[:80]:
                tx = ' / '.join((x['text'] or '').replace('\r', '⏎') + (f" 〔書体 {','.join(x['fonts'])}{'・文字数自由' if x['resizable'] else '・元の文字数以内'}〕" if x['fonts'] else '') for x in r['texts'])
                lines.append(f"- [{r['index']}] {r['sec'][0]:.2f}-{r['sec'][1]:.2f}s {r['name']} speed={r['speed']} fx={','.join(r['effects'])} {tx}")
            lines.append('')
    styles = sorted({e.findtext('.//Name') for e in P.byuid.values() if e.tag == 'StyleProjectItem' and e.findtext('.//Name')})
    out['text_styles'] = styles
    lines += ['## プロジェクト内のテキストスタイル', ' / '.join(styles) or '（なし）', '']
    od = Path(outdir); od.mkdir(parents=True, exist_ok=True)
    (od / 'prproj_analysis.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    (od / 'prproj_analysis.md').write_text('\n'.join(lines), encoding='utf-8')
    print(od / 'prproj_analysis.md')

# ---------------------------------------------------------------- text resize safety
_SIB_CACHE = {}
def _all_blobs(P):
    key = id(P)
    if key not in _SIB_CACHE:
        bl = []
        for trs in (P.V,):
            for t in trs:
                for it in P.items(t):
                    for comp, pe in P.text_params(it): bl.append(blob_of(pe))
        _SIB_CACHE[key] = bl
    return _SIB_CACHE[key]

def _preserve_offsets(b, sib):
    """b の文字を sib の文字に変えたとき sib と一致するか。一致しない位置が「文字列の後ろの固定データ」だけなら、その相対位置を返す"""
    ft = find_text(sib)
    if not ft: return None
    try: nb, _ = set_text(b, ft[3])
    except Exception: return None
    if len(nb) != len(sib): return None
    diffs = [o for o in range(0, len(nb), 4) if nb[o:o+4] != sib[o:o+4]]
    if not diffs: return []
    f2, s2, L2, _ = find_text(sib); e2 = s2 + 4 + ((L2 + 1 + 3) // 4) * 4
    fb, sb, Lb, _ = find_text(b); eb = sb + 4 + ((Lb + 1 + 3) // 4) * 4
    rel = []
    for o in diffs:
        if o < e2 or len(diffs) > 3: return None
        r = o - e2
        if b[eb + r: eb + r + 4] != sib[o:o+4]: return None   # 固定データではない
        rel.append(r)
    return rel

def resizable(P, b):
    ft = find_text(b)
    if not ft: return False
    for sib in _all_blobs(P):
        if sib is b or sib == b: continue
        if find_text(sib) and find_text(sib)[3] == ft[3]: continue
        if _preserve_offsets(b, sib) is not None: return True
    return False

def put_text(P, pe, comp, new):
    b = blob_of(pe)
    f, s, L, old = find_text(b)
    best = None
    for sib in _all_blobs(P):
        if sib == b: continue
        po = _preserve_offsets(b, sib)
        if po is not None: best = po; break
    if best is not None:
        e = s + 4 + ((L + 1 + 3) // 4) * 4
        keep = {r: b[e + r:e + r + 4] for r in best}
        nb, _ = set_text(b, new)
        f2, s2, L2, _ = find_text(nb); e2 = s2 + 4 + ((L2 + 1 + 3) // 4) * 4
        nb = bytearray(nb)
        for r, v in keep.items(): nb[e2 + r:e2 + r + 4] = v
        nb = bytes(nb); mode = 'resize'
    else:
        oldpad = ((L + 1 + 3) // 4) * 4
        t = new
        if ((len(t.encode()) + 1 + 3) // 4) * 4 > oldpad:
            raise SystemExit(f'ERROR: このテロップ枠には長すぎます（同じ長さまで）: {new!r}  元: {old!r}  最大 {oldpad-1} バイト')
        while ((len(t.encode()) + 1 + 3) // 4) * 4 < oldpad: t += ZW
        nb, _ = set_text(b, t); mode = 'pad'
        assert len(nb) == len(b)
    sk = pe.find('StartKeyframeValue')
    sk.text = base64.b64encode(nb).decode()
    if 'BinaryHash' in sk.attrib:
        sk.attrib['BinaryHash'] = str(uuid.uuid4())[:24] + f'{len(nb)+12:08x}'
    inst = comp.find('.//InstanceName')
    if inst is not None: inst.text = new.replace('\r', ' ')
    return old, mode

# ---------------------------------------------------------------- apply
def set_time(P, it, f0, f1):
    F = P.F
    tr = it.find('./ClipTrackItem/TrackItem'); st = tr.find('Start'); en = tr.find('End')
    if f0 == 0:
        if st is not None: tr.remove(st)
    else:
        if st is None:
            st = ET.Element('Start'); tr.insert(list(tr).index(en), st)
        st.text = str(f0 * F)
    en.text = str(f1 * F)

def set_clip(P, it, f0, f1, src_in_sec=None, speed=None):
    c = P.clip(it).find('Clip')
    ip = c.find('InPoint'); op = c.find('OutPoint')
    if src_in_sec is not None: ip.text = str(round(src_in_sec * TICKS))
    sp = speed if speed is not None else float(c.findtext('PlaybackSpeed') or 1)
    if ip is None or op is None: return
    op.text = str(int(ip.text) + round((f1 - f0) * P.F * sp))

def dftc_frames(tc, fps=29.97):
    h, m, s, f = [int(x) for x in re.split('[:;]', tc)]
    nom = round(fps)
    if ';' in tc:
        tm = h * 60 + m
        return (h * 3600 + m * 60 + s) * nom + f - 2 * (tm - tm // 10)
    return (h * 3600 + m * 60 + s) * nom + f


# ---------------------------------------------------------------- clone (同じ枠を何度でも使う)
def _key(e): return ('id', e.attrib['ObjectID']) if 'ObjectID' in e.attrib else ('uid', e.attrib.get('ObjectUID'))
def _refs(e):
    for x in e.iter():
        if x is e: continue
        if 'ObjectRef' in x.attrib: yield x, ('id', x.attrib['ObjectRef'])
        if 'ObjectURef' in x.attrib: yield x, ('uid', x.attrib['ObjectURef'])
def _inbound(P):
    if getattr(P, '_inb', None) is None:
        inb = {}
        for e in P.r:
            for _, k in _refs(e): inb.setdefault(k, set()).add(id(e))
        P._inb = inb
    return P._inb
def _get(P, k): return P.byid.get(k[1]) if k[0] == 'id' else P.byuid.get(k[1])
def _next_node_id(P):
    if getattr(P, '_node_id', None) is None:
        ids = [int(x.text) for n in P.r.iter('Node') for x in n.findall('ID') if (x.text or '').isdigit()]
        P._node_id = max([i for i in ids if i < 4000000000] or [1000000])
    P._node_id += 1
    return P._node_id
def clone_item(P, it):
    """トラック上のクリップ（テロップのグラフィック等）を、中身ごと新しい ID で複製して返す。
    ほかのクリップと共有しているもの（素材のマスタークリップ・テキストスタイル等）は複製せず共有のまま。"""
    inb = _inbound(P)
    full, stack = {}, [it]
    while stack:
        e = stack.pop()
        if id(e) in full: continue
        full[id(e)] = e
        for _, k in _refs(e):
            t = _get(P, k)
            if t is not None: stack.append(t)
    shared = {i for i, e in full.items() if e is not it and any(src not in full for src in inb.get(_key(e), ()))}
    take, stack = {}, [it]
    while stack:
        e = stack.pop()
        if id(e) in take or id(e) in shared: continue
        take[id(e)] = e
        for _, k in _refs(e):
            t = _get(P, k)
            if t is not None: stack.append(t)
    nid = [max(int(x) for x in P.byid) + 1]
    remap = {}
    for e in take.values():
        k = _key(e)
        if k[0] == 'id': remap[k] = ('id', str(nid[0])); nid[0] += 1
        else: remap[k] = ('uid', str(uuid.uuid4()))
    new_root = None
    for e in take.values():
        c = copy.deepcopy(e); k = _key(e); nk = remap[k]
        c.attrib['ObjectID' if nk[0] == 'id' else 'ObjectUID'] = nk[1]
        for x, rk in list(_refs(c)):
            if rk in remap:
                x.attrib['ObjectRef' if rk[0] == 'id' else 'ObjectURef'] = remap[rk][1]
        for nd in c.iter('Node'):   # タイムライン上の固有番号（Node ID）は重複させない（重複すると Premiere で選択・編集できない）
            x = nd.find('ID')
            if x is not None and (x.text or '').isdigit():
                x.text = str(_next_node_id(P))
        for cid in c.iter('ClipID'):   # クリップ固有の ID も振り直す
            cid.text = str(uuid.uuid4())
        # 注意: グラフィックの Media の FilePath（数字）は書き換えない。書き換えると Premiere がテキストとして編集できなくなる（2026-12-11 実機で確認）
        P.r.append(c)
        if nk[0] == 'id': P.byid[nk[1]] = c
        else: P.byuid[nk[1]] = c
        if e is it: new_root = c
    P._inb = None
    return new_root

def apply(tpl, plan_path, outp):
    plan = json.loads(Path(plan_path).read_text(encoding='utf-8'))
    P = Proj(load(tpl)); F = P.F; log = []
    total = plan['total_frames']
    # link map
    links = [P.ref(l) for l in P.seq.findall('.//LinkContainer/Links/Link')]
    partner = {}
    for l in links:
        tis = [P.ref(x) for x in l.findall('.//TrackItems/TrackItem')]
        for a in tis:
            partner[a.attrib['ObjectID']] = [b for b in tis if b is not a]
    keep = {}   # track element -> list of items
    tracks = {f'V{i+1}': t for i, t in enumerate(P.V)} | {f'A{i+1}': t for i, t in enumerate(P.A)}
    for name in tracks: keep[name] = []
    owner = {}
    for name, t in tracks.items():
        for it in P.items(t): owner[it.attrib['ObjectID']] = name
    used_links = set()
    used = {}
    for spec in plan['items']:
        t = tracks[spec['track']]; its = P.items(t); it = its[spec['index']]
        uk = (spec['track'], spec['index'])
        if uk in used:   # 2回目以降は複製して使う（テロップ枠を何個でも増やせる）
            if partner.get(it.attrib['ObjectID']):
                raise SystemExit(f"ERROR: {spec['track']}[{spec['index']}] は音声とリンクしたクリップなので複製できません。別のクリップを使ってください")
            it = clone_item(P, it); owner[it.attrib['ObjectID']] = spec['track']
        used[uk] = True
        s0, s1 = P.span(it); s0 = round(s0 / F); s1 = round(s1 / F)
        if 'shift' in spec:
            f0, f1 = s0 + spec['shift'], s1 + spec['shift']
        elif spec.get('keep_length'):
            f0 = spec['t0']; f1 = f0 + (s1 - s0)
        else:
            f0, f1 = spec['t0'], spec['t1']
        group = [it] + partner.get(it.attrib['ObjectID'], [])
        for g in group:
            set_time(P, g, f0, f1)
            if not ('shift' in spec or spec.get('keep_length')):
                set_clip(P, g, f0, f1, spec.get('src_in_sec'), spec.get('speed'))
            keep[owner[g.attrib['ObjectID']]].append(g)
        for l in links:
            if any(P.ref(x) is it for x in l.findall('.//TrackItems/TrackItem')): used_links.add(l.attrib['ObjectID'])
        for k, txt in enumerate(spec.get('texts') or []):
            if txt is None: continue
            tps = P.text_params(it)
            old, mode = put_text(P, tps[k][1], tps[k][0], txt)
            log.append(f"{spec['track']}[{spec['index']}] {old!r} -> {txt!r} ({mode})")
    for name in plan.get('keep_tracks', []):
        for it in P.items(tracks[name]):
            set_time(P, it, 0, total); set_clip(P, it, 0, total); keep[name].append(it)
    # overlap check / audio auto-move
    def spn(it): return P.span(it)
    for name in list(keep):
        arr = sorted(set(keep[name]), key=lambda x: spn(x)[0]); keep[name] = arr
    for name in list(keep):
        if not name.startswith('A'): continue
        arr = keep[name]; k = 1
        while k < len(arr):
            if spn(arr[k])[0] < spn(arr[k-1])[1]:
                moved = False
                for other in sorted(n for n in keep if n.startswith('A') and n != name and not n == 'A1'):
                    if all(spn(x)[1] <= spn(arr[k])[0] or spn(x)[0] >= spn(arr[k])[1] for x in keep[other]):
                        keep[other].append(arr.pop(k)); keep[other].sort(key=lambda x: spn(x)[0]); moved = True
                        log.append(f'効果音を {name}→{other} に移動（重なり回避）'); break
                if not moved:
                    a0, _ = spn(arr[k-1]); set_time(P, arr[k-1], round(a0 / F), round(spn(arr[k])[0] / F))
                    set_clip(P, arr[k-1], round(a0 / F), round(spn(arr[k])[0] / F)); log.append(f'{name}: 重なった効果音を短縮'); k += 1
            else: k += 1
    for name, t in tracks.items():
        arr = keep[name]
        for a, b in zip(arr, arr[1:]):
            if spn(b)[0] < spn(a)[1]: raise SystemExit(f'ERROR: {name} でクリップが重なっています')
        ti = t.find('.//ClipItems/TrackItems')
        for x in list(ti): ti.remove(x)
        for i, it in enumerate(arr): ET.SubElement(ti, 'TrackItem', {'Index': str(i), 'ObjectRef': it.attrib['ObjectID']})
    lc = P.seq.find('.//LinkContainer/Links')
    if lc is not None:
        for x in list(lc): lc.remove(x)
        for i, lid in enumerate(sorted(used_links, key=int)): ET.SubElement(lc, 'Link', {'Index': str(i), 'ObjectRef': lid})
    # media
    swaps = plan.get('media_swap', [])
    rd = plan.get('relink_dir')
    for e in P.byuid.values():
        if e.tag != 'Media': continue
        fp = e.findtext('FilePath')
        if not fp or not re.search(r'[\\/]', fp): continue
        base = ntpath.basename(fp)
        for sw in swaps:
            if sw['old_name'] in base or sw['old_name'] == e.findtext('Title'):
                base = sw['new_file']
                e.find('Title').text = sw['new_file']
                if e.find('FileKey') is not None: e.find('FileKey').text = str(uuid.uuid4())
                for tag in ('ModificationState', 'CCFileModTime'):
                    x = e.find(tag)
                    if x is not None: e.remove(x)
                x = e.find('ContentAndMetadataState')
                if x is not None: x.text = str(uuid.uuid4())[:24] + '00000024'
                if sw.get('timecode') and e.find('AlternateStart') is not None:
                    e.find('AlternateStart').text = str(dftc_frames(sw['timecode']) * F)
                for sref in ('AudioStream', 'VideoStream'):
                    st = P.ref(e.find(sref))
                    if st is None: continue
                    if sw.get('duration_frames'): st.find('Duration').text = str(sw['duration_frames'] * F)
                    pk = st.find('PeakFilePath')
                    if pk is not None: st.remove(pk)
                sw['_hit'] = True
        if rd:
            newp = rd.rstrip('/') + '/' + base
            e.find('FilePath').text = newp
            if e.find('ActualMediaFilePath') is not None: e.find('ActualMediaFilePath').text = newp
            for rp in e.findall('RelativePath'): rp.text = './' + Path(rd).name + '/' + base
    for sw in swaps:
        for e in P.byuid.values():
            if e.tag == 'MasterClip' and e.findtext('Name') in (sw['old_name'], sw['old_name'] + '.mp4'):
                li = P.ref(e.find('LoggingInfo'))
                if li is not None and sw.get('timecode') and sw.get('duration_frames'):
                    a = dftc_frames(sw['timecode']) * F
                    li.find('MediaInPoint').text = str(a); li.find('MediaOutPoint').text = str(a + sw['duration_frames'] * F)
    xml = ET.tostring(P.r, encoding='unicode')
    for sw in swaps:
        xml = xml.replace(sw['old_name'], sw['new_file'])
    old_seq = P.seq.findtext('.//Node/Properties/../../Name') or None
    if plan.get('sequence_name'):
        nm = [e for e in P.r.iter('Name') if e.text and e.text == old_seq]
        seqname = None
        for e in P.byuid.values():
            pass
        # sequence name lives in ClipProjectItem/MasterClip names; replace the old one everywhere
        oldname = None
        for e in P.byuid.values():
            if e.tag == 'ClipProjectItem':
                mc = P.ref(e.find('.//MasterClip'))
                if mc is not None and any(P.ref(c) is not None and P.ref(c).tag == 'VideoClip' and P.ref(P.ref(c).find('.//Source')) is not None and P.ref(P.ref(c).find('.//Source')).tag == 'VideoSequenceSource' for c in mc.findall('.//Clips/Clip')):
                    oldname = e.findtext('.//Name')
        if oldname: xml = xml.replace(oldname, plan['sequence_name'])
    T = total * F
    xml = re.sub(r'"OutPoint":\d+', f'"OutPoint":{T}', xml)
    xml = re.sub(r'"CustomOut":\d+', f'"CustomOut":{T}', xml)
    xml = re.sub(r'"WorkOut":\d+', f'"WorkOut":{T}', xml)
    xml = re.sub(r'"CTI":\d+', '"CTI":0', xml)
    data = ('<?xml version="1.0" encoding="UTF-8" ?>\n' + xml).encode('utf-8')
    Path(outp).parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(outp, 'wb') as g: g.write(data)
    # verify
    ids = set(re.findall(r'ObjectID="(\d+)"', xml))
    bad = [m for m in re.findall(r'ObjectRef="(\d+)"', xml) if m not in ids]
    print('\n'.join(log))
    print(f'OK: {outp}  長さ {total*F/TICKS:.2f}秒  参照切れ {len(bad)}')

if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'analyze': analyze(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else '.')
    elif len(sys.argv) >= 5 and sys.argv[1] == 'apply': apply(sys.argv[2], sys.argv[3], sys.argv[4])
    else: print(__doc__)
