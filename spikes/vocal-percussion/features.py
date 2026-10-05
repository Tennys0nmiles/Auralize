"""Per-event features for AVP (Personal non-discarded + Fixed). Caches to features.npz.
Feature sets: 'hand' (MFCC+spectral+envelope, ~60-d), 'mel' (40x24 log-mel patch), 'effat' (EfficientAT mn04 embedding),
'ced' (CED-tiny AudioSet logits). Research use only.
"""
import sys, os, time
import numpy as np, librosa, torch
sys.path.insert(0, '/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp')
from avp_common import participants, load_file, FILE2CLASS

SR = 22050
HOP = 128
OUT = '/tmp/claude-1000/-home-xesun/d2758244-e0ff-456e-ba41-7a66612c89cc/scratchpad/exp/features.npz'

torch.set_num_threads(4)
sys.path.insert(0, '/mnt/data/Auralize/models/emb/EfficientAT')
os.chdir('/mnt/data/Auralize/models/emb/EfficientAT')  # get_model looks for resources/ relative to cwd
from models.mn.model import get_model as get_mn
from models.preprocess import AugmentMelSTFT
effat = get_mn(pretrained_name='mn04_as', width_mult=0.4).eval()
effat_mel = AugmentMelSTFT(n_mels=128, sr=32000, win_length=800, hopsize=320).eval()
import onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = 4
ced = ort.InferenceSession('/mnt/data/Auralize/models/emb/ced-tiny/model.onnx', so, providers=['CPUExecutionProvider'])

BANDS = [0, 300, 800, 1600, 4000, 7000, 11025]


def hand_features(seg):
    S = np.abs(librosa.stft(seg, n_fft=1024, hop_length=HOP, center=True))
    P = S**2
    freqs = librosa.fft_frequencies(sr=SR, n_fft=1024)
    mel = librosa.feature.melspectrogram(S=P, sr=SR, n_mels=40)
    mf = librosa.feature.mfcc(S=librosa.power_to_db(mel), n_mfcc=13)
    nfr = mf.shape[1]
    early = slice(0, max(1, min(nfr, int(0.06 * SR / HOP))))
    cen = librosa.feature.spectral_centroid(S=S, sr=SR)[0]
    roll = librosa.feature.spectral_rolloff(S=S, sr=SR, roll_percent=0.85)[0]
    flat = librosa.feature.spectral_flatness(S=S)[0]
    bw = librosa.feature.spectral_bandwidth(S=S, sr=SR)[0]
    zcr = librosa.feature.zero_crossing_rate(seg, frame_length=512, hop_length=HOP)[0]
    be = []
    Pe = P[:, early].sum(1)
    tot = Pe.sum() + 1e-12
    for lo, hi in zip(BANDS[:-1], BANDS[1:]):
        be.append(Pe[(freqs >= lo) & (freqs < hi)].sum() / tot)
    rms = librosa.feature.rms(y=seg, frame_length=256, hop_length=64)[0]
    db = 20 * np.log10(rms + 1e-6)
    pk = int(np.argmax(db))
    t = np.arange(len(db)) * 64 / SR
    after = db[pk:] - db[pk]
    dec20 = t[pk + np.argmax(after < -20)] - t[pk] if np.any(after < -20) else t[-1] - t[pk]
    dur30 = (db > db[pk] - 30).sum() * 64 / SR
    tc = (rms * t).sum() / (rms.sum() + 1e-12)
    f = np.concatenate([mf.mean(1), mf.std(1), mf[:, early].mean(1),
                        [cen.mean(), cen[early].mean(), roll.mean(), flat.mean(), bw.mean(), zcr.mean(),
                         t[pk], dec20, dur30, tc, db[pk]], be])
    return f.astype(np.float32)


def mel_patch(seg):
    m = librosa.feature.melspectrogram(y=seg, sr=SR, n_fft=1024, hop_length=HOP, n_mels=40, center=False)
    m = librosa.power_to_db(m + 1e-10)
    out = np.full((40, 24), -100.0, np.float32)
    n = min(24, m.shape[1]); out[:, :n] = m[:, :n]
    out = out - out.max()
    return np.maximum(out, -80).ravel()


def main():
    rows = []
    t0 = time.perf_counter()
    for sub in ['Personal', 'Fixed']:
        for p in participants(sub):
            for kind in list(FILE2CLASS.keys()) + ['Improvisation']:
                y44, sr, on, lab = load_file(sub, p, kind)
                y = librosa.resample(y44, orig_sr=sr, target_sr=SR)
                y32 = librosa.resample(y44, orig_sr=sr, target_sr=32000)
                y16 = librosa.resample(y44, orig_sr=sr, target_sr=16000)
                order = np.argsort(on); on = on[order]; lab = [lab[i] for i in order]
                for i, (o, l) in enumerate(zip(on, lab)):
                    nxt = on[i + 1] if i + 1 < len(on) else o + 1.0
                    end = min(o + 0.25, nxt - 0.005)
                    end = max(end, o + 0.04)
                    a, b = int(max(0, o - 0.01) * SR), int(end * SR)
                    seg = y[a:b]
                    if len(seg) < 512: seg = np.pad(seg, (0, 512 - len(seg)))
                    # fixed-size patch is taken from onset regardless of next onset (as a real system would)
                    patch = mel_patch(y[a:a + int(0.16 * SR)] if a + int(0.16*SR) <= len(y) else np.pad(y[a:], (0, int(0.16*SR))))
                    # embeddings on the clipped segment, zero padded
                    s32 = y32[int(max(0, o - 0.01) * 32000):int(end * 32000)]
                    s32 = np.pad(s32, (0, max(0, 16000 - len(s32))))[:16000]
                    with torch.no_grad():
                        spec = effat_mel(torch.from_numpy(s32[None].astype(np.float32))).unsqueeze(1)
                        out = effat(spec)
                        emb = out[1] if isinstance(out, tuple) else out
                    s16 = y16[int(max(0, o - 0.01) * 16000):int(end * 16000)]
                    s16 = np.pad(s16, (0, max(0, 16000 - len(s16))))[:16000].astype(np.float32)
                    logits = ced.run(None, {'waveform': s16[None]})[0][0]
                    rows.append(dict(sub=sub, p=p, kind=kind, label=l, onset=o,
                                     hand=hand_features(seg), mel=patch, effat=emb[0].numpy().astype(np.float32),
                                     ced=logits.astype(np.float32)))
            print(sub, p, len(rows), f'{time.perf_counter()-t0:.0f}s', flush=True)
    np.savez_compressed(OUT,
                        sub=np.array([r['sub'] for r in rows]), p=np.array([r['p'] for r in rows]),
                        kind=np.array([r['kind'] for r in rows]), label=np.array([r['label'] for r in rows]),
                        onset=np.array([r['onset'] for r in rows]),
                        hand=np.stack([r['hand'] for r in rows]), mel=np.stack([r['mel'] for r in rows]),
                        effat=np.stack([r['effat'] for r in rows]), ced=np.stack([r['ced'] for r in rows]))
    print('saved', OUT, len(rows))


if __name__ == '__main__':
    main()
