"""Persistent SOME worker (openvpi/SOME, MIT code; checkpoint 0119_continuous256_5spk) for the Lab's melody tab.
Runs in its own venv (see setup_some.sh). Protocol: one JSON object per line on stdin {"wav": path} ->
one JSON line on stdout {"notes": [[t0, t1, midi_float], ...]} (times in s from the start of the file) or {"error": ...}."""
import importlib, json, os, pathlib, sys
HOME = os.environ.get('AURALIZE_HOME') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # this folder is <AURALIZE_HOME>/ext/render-poc
ROOT = os.environ.get('SOME_ROOT', os.path.join(HOME, 'models/some'))
sys.path.insert(0, f'{ROOT}/repo'); os.chdir(f'{ROOT}/repo')
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import librosa, numpy as np, yaml, torch
    import inference
    from utils.slicer2 import Slicer
    torch.set_num_threads(int(os.environ.get('SOME_THREADS', 4)))
    if os.environ.get('SOME_MMAP', '1') == '1':
        # weights memory-mapped from the checkpoint and used in place (same bytes, identical results): they count as
        # reclaimable file cache instead of ~0.5 GB of private memory inside the Lab's memory cap
        _load, _lsd = torch.load, torch.nn.Module.load_state_dict
        torch.load = lambda *a, **k: _load(*a, **dict(k, mmap=True))
        torch.nn.Module.load_state_dict = lambda self, sd, strict=True, assign=False: _lsd(self, sd, strict=strict, assign=True)
    CK = pathlib.Path(f'{ROOT}/ckpt/0119_continuous256_5spk/model_ckpt_steps_100000_simplified.ckpt')
    config = yaml.safe_load(open(CK.with_name('config.yaml')))
    ic = inference.task_inference_mapping[config['task_cls']]
    inf = getattr(importlib.import_module('.'.join(ic.split('.')[:-1])), ic.split('.')[-1])(config=config, model_path=CK)
    if os.environ.get('SOME_MMAP', '1') == '1':
        torch.load, torch.nn.Module.load_state_dict = _load, _lsd
SR = config['audio_sample_rate']


def notes_of(path):
    w, _ = librosa.load(path, sr=SR, mono=True)
    chunks = Slicer(sr=SR, max_sil_kept=1000).slice(w)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        res = inf.infer([c['waveform'] for c in chunks])
    out = []
    for c, r in zip(chunks, res):
        t = c['offset']
        for m, d, rest in zip(r['note_midi'], r['note_dur'], r['note_rest']):
            if not rest: out.append([round(float(t), 4), round(float(t + d), 4), round(float(m), 3)])
            t += float(d)
    return out


print(json.dumps({'ready': True}), flush=True)
for line in sys.stdin:
    try:
        req = json.loads(line)
        print(json.dumps({'notes': notes_of(req['wav'])}), flush=True)
    except Exception as ex:
        print(json.dumps({'error': str(ex)}), flush=True)
