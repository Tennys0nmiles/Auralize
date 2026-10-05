"""Vocal-percussion hit classification for the Lab (kick / snare / hat).
Features: session 2's 'hand' set (MFCC + spectral + envelope, 61-d; spikes/vocal-percussion/features.py), on the segment
from 10 ms before the onset to min(onset + 250 ms, next onset - 5 ms).
Before the user teaches anything: logistic regression trained on AVP (Zenodo 3250230, CC BY 4.0; open+closed hats
merged into 'hat'), stored as plain JSON (drums_model.json). Once the user has >= 2 examples of every class (taught
or corrected): k-NN on the user's own examples, standardised with the AVP scaler (session 2: few-shot K5 kNN 0.80 vs
zero-shot 0.56-0.63 on 4 classes)."""
import json, os
import numpy as np

SR = 22050
HOP = 128
BANDS = [0, 300, 800, 1600, 4000, 7000, 11025]
CLASSES = ['kick', 'snare', 'hat']
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drums_model.json')
_M = None


def hand_features(seg):
    import librosa
    if len(seg) < 512: seg = np.pad(seg, (0, 512 - len(seg)))
    S = np.abs(librosa.stft(seg, n_fft=1024, hop_length=HOP, center=True))
    P = S ** 2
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
    Pe = P[:, early].sum(1); tot = Pe.sum() + 1e-12
    be = [Pe[(freqs >= lo) & (freqs < hi)].sum() / tot for lo, hi in zip(BANDS[:-1], BANDS[1:])]
    rms = librosa.feature.rms(y=seg, frame_length=256, hop_length=64)[0]
    db = 20 * np.log10(rms + 1e-6)
    pk = int(np.argmax(db)); t = np.arange(len(db)) * 64 / SR
    after = db[pk:] - db[pk]
    dec20 = t[pk + np.argmax(after < -20)] - t[pk] if np.any(after < -20) else t[-1] - t[pk]
    dur30 = (db > db[pk] - 30).sum() * 64 / SR
    tc = (rms * t).sum() / (rms.sum() + 1e-12)
    f = np.concatenate([mf.mean(1), mf.std(1), mf[:, early].mean(1),
                        [cen.mean(), cen[early].mean(), roll.mean(), flat.mean(), bw.mean(), zcr.mean(),
                         t[pk], dec20, dur30, tc, db[pk]], be])
    return f.astype(np.float64)


def segment(y22, onsets, i):
    o = onsets[i]; nxt = onsets[i + 1] if i + 1 < len(onsets) else o + 1.0
    end = max(min(o + 0.25, nxt - 0.005), o + 0.04)
    return y22[int(max(0, o - 0.01) * SR):int(end * SR)]


def features_for(y22, onsets):
    return [hand_features(segment(y22, onsets, i)) for i in range(len(onsets))]


def level_db(f):
    return float(f[44])  # peak RMS level (dB) inside the hand features


def model():
    global _M
    if _M is None:
        m = json.load(open(MODEL))
        _M = {k: (np.array(v) if isinstance(v, list) else v) for k, v in m.items()}
    return _M


def classify(F, X, y, k=5):
    """F: features of one hit; X, y: the user's examples. Returns (class, how, confidence)."""
    m = model(); mu, sd = m['mean'], m['scale']
    z = (np.asarray(F) - mu) / sd
    if len(y) >= 6 and all(y.count(c) >= 2 for c in CLASSES):
        Z = (np.asarray(X) - mu) / sd
        d = np.sqrt(((Z - z) ** 2).sum(1))
        idx = np.argsort(d)[:min(k, len(y))]
        w = {c: 0.0 for c in CLASSES}
        for i in idx: w[y[i]] += 1.0 / (d[i] + 1e-6)
        c = max(w, key=w.get)
        return c, 'you', round(w[c] / sum(w.values()), 2)
    logit = m['coef'] @ z + m['intercept']
    p = np.exp(logit - logit.max()); p /= p.sum()
    j = int(np.argmax(p))
    return m['classes'][j], 'model', round(float(p[j]), 2)
