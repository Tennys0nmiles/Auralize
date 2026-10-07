"""MIDI export of the Studio loop or the whole song: one track per layer (lines with their General MIDI program, drums
on the drum channel). Notes come from the layer's own edits when there are some, else from its recording.
No dependencies: a format-1 file written by hand. 96 ticks per quarter, so a 16th = 24 ticks."""
import json, re, struct

PPQ, STEP = 96, 24
DRUM = dict(kick=36, snare=38, hat=42)
MELODIC = [c for c in range(16) if c != 9]
WAVE_PROGRAM = dict(square=80, sawtooth=81, triangle=80, sine=80)   # Lead 1 (square) / Lead 2 (sawtooth)


def vlq(n):
    out = [n & 0x7F]; n >>= 7
    while n: out.append((n & 0x7F) | 0x80); n >>= 7
    return bytes(reversed(out))


def track(events, name):
    """events: [(tick, bytes)] -> an MTrk chunk with a name and end-of-track."""
    data = b'\x00\xff\x03' + vlq(len(name.encode())) + name.encode()
    t = 0
    for tick, msg in sorted(events, key=lambda e: (e[0], e[1][0] & 0xF0 == 0x90)):   # note-offs before note-ons at a tick
        data += vlq(max(0, tick - t)) + msg; t = tick
    data += b'\x00\xff\x2f\x00'
    return b'MTrk' + struct.pack('>I', len(data)) + data


def program_of(code, gm):
    m = re.search(r'\.s\("(gm_[a-z0-9_]+)"\)', code)
    if m and m.group(1) in gm:
        try: return int(gm[m.group(1)]['font'][:3])
        except (KeyError, ValueError): return 0
    m = re.search(r'\.s\("(sine|triangle|square|sawtooth)"\)', code)
    return WAVE_PROGRAM.get(m.group(1), 80) if m else 0


def layer_content(l, take):
    """('notes', [(s0, s1, midi)]) or ('hits', [(step, cls, vel)])."""
    e = l.get('edited') or {}
    if l.get('kind') == 'beat' or l.get('mode') == 'rhythm':
        hs = e.get('hits') or [h for h in take.get('hits', []) if h.get('step') is not None]
        return 'hits', [(int(h['step']), h['cls'], float(h.get('vel', 0.9))) for h in hs]
    ns = e.get('notes') or [n for n in take.get('notes', []) if n.get('midi') is not None and n.get('s0') is not None]
    k = 12 * int(l.get('octave') or 0)
    return 'notes', [(int(n['s0']), int(n['s1']), int(round(n['midi'])) + k) for n in ns]


def build(sections, bpm, takes, gm):
    """sections: [(offset_steps, loop_steps, repeats, [layers], label)]. Returns the .mid bytes."""
    tracks = {}; chan = 0
    for off, loop_steps, times, layers, label in sections:
        for l in layers:
            if l.get('mute') or l.get('kind') == 'audio': continue   # a plain recording has no notes to export
            kind, content = layer_content(l, takes[l['take']])
            key = (label, l['id']); bars = int(l.get('bars') or 1); lsteps = bars * 16
            if key not in tracks:
                if kind == 'hits': ch = 9   # the General MIDI drum channel
                else: ch = MELODIC[chan % len(MELODIC)]; chan += 1
                tracks[key] = dict(name=f"{label}: {l.get('label') or l.get('name')}", ch=ch, ev=[],
                                   prog=None if kind == 'hits' else program_of(l['code'], gm))
            T = tracks[key]
            for rep in range(times * max(1, loop_steps // lsteps)):
                base = (off + rep * lsteps) * STEP
                if kind == 'hits':
                    for st, cls, vel in content:
                        n = DRUM.get(cls, 38); v = max(1, min(127, int(vel * 110)))
                        T['ev'] += [(base + st * STEP, bytes([0x99, n, v])), (base + st * STEP + STEP // 2, bytes([0x89, n, 0]))]
                else:
                    for s0, s1, m in content:
                        if not 0 <= m <= 127: continue
                        T['ev'] += [(base + s0 * STEP, bytes([0x90 | T['ch'], m, 96])), (base + s1 * STEP - 1, bytes([0x80 | T['ch'], m, 0]))]
    head = b'MThd' + struct.pack('>IHHH', 6, 1, len(tracks) + 1, PPQ)
    tempo = [(0, b'\xff\x51\x03' + struct.pack('>I', int(60_000_000 / bpm))[1:]), (0, b'\xff\x58\x04\x04\x02\x18\x08')]   # tempo, 4/4
    out = head + track(tempo, 'tempo')
    for T in tracks.values():
        ev = list(T['ev'])
        if T['prog'] is not None: ev.insert(0, (0, bytes([0xC0 | T['ch'], T['prog']])))
        out += track(ev, T['name'])
    return out
