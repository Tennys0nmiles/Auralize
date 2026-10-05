"""Uniform wrappers around f0 estimators for a quick local benchmark.

Every estimator returns (times_s, f0_hz, conf, voiced_default):
  f0_hz  : best pitch guess per frame (>0 where the method gives a guess, else 0)
  conf   : confidence/periodicity in [0,1] (or 1/0 if the method only gives a decision)
  voiced_default : bool array, the method's own / documented default voicing decision
Input audio is mono float32 at 16 kHz unless noted (each wrapper resamples if needed).
"""
import os
import numpy as np
import soxr

SR = 16000
FMIN_DEFAULT = 60.0
FMAX_DEFAULT = 1100.0
_cache = {}


def _rs(x, sr_in, sr_out):
    if sr_in == sr_out:
        return x.astype(np.float32)
    return soxr.resample(x.astype(np.float32), sr_in, sr_out).astype(np.float32)


# ---------------------------------------------------------------- DSP baselines
def pyin(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import librosa
    f0, vflag, vprob = librosa.pyin(x, fmin=fmin, fmax=fmax, sr=SR, frame_length=1024,
                                    hop_length=160, center=True, fill_na=None)
    t = librosa.times_like(f0, sr=SR, hop_length=160)
    f0 = np.nan_to_num(f0, nan=0.0)
    return t, f0, vprob, vflag.astype(bool)


def yin(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import librosa
    f0 = librosa.yin(x, fmin=fmin, fmax=fmax, sr=SR, frame_length=1024, hop_length=160,
                     center=True, trough_threshold=0.1)
    t = librosa.times_like(f0, sr=SR, hop_length=160)
    # YIN has no voicing decision: use an energy gate (frame RMS within 35 dB of the clip max)
    rms = librosa.feature.rms(y=x, frame_length=1024, hop_length=160, center=True)[0][: len(f0)]
    db = 20 * np.log10(rms + 1e-9)
    voiced = db > (db.max() - 35)
    return t, f0, voiced.astype(float), voiced


def harvest(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import pyworld
    f0, t = pyworld.harvest(x.astype(np.float64), SR, f0_floor=fmin, f0_ceil=fmax, frame_period=10.0)
    v = f0 > 0
    return t, f0, v.astype(float), v


def dio(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import pyworld
    xd = x.astype(np.float64)
    f0, t = pyworld.dio(xd, SR, f0_floor=fmin, f0_ceil=fmax, frame_period=10.0)
    f0 = pyworld.stonemask(xd, f0, t, SR)
    v = f0 > 0
    return t, f0, v.astype(float), v


def praat(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import parselmouth
    snd = parselmouth.Sound(x.astype(np.float64), sampling_frequency=SR)
    p = snd.to_pitch_ac(time_step=0.01, pitch_floor=fmin, pitch_ceiling=fmax)
    f0 = p.selected_array['frequency']
    t = p.xs()
    v = f0 > 0
    return t, f0, v.astype(float), v


def swipe(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import pysptk
    f0 = pysptk.swipe(x.astype(np.float64), fs=SR, hopsize=160, min=fmin, max=fmax,
                      threshold=0.3, otype="f0")
    t = np.arange(len(f0)) * 0.01
    v = f0 > 0
    return t, f0, v.astype(float), v


def rapt(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import pysptk
    f0 = pysptk.rapt((x * 32767).astype(np.float32), fs=SR, hopsize=160, min=fmin, max=fmax,
                     voice_bias=0.0, otype="f0")
    t = np.arange(len(f0)) * 0.01
    v = f0 > 0
    return t, f0, v.astype(float), v


# ---------------------------------------------------------------- neural
def _torchcrepe(x, model, fmin, fmax):
    import torch, torchcrepe
    a = torch.from_numpy(x)[None]
    pitch, per = torchcrepe.predict(a, SR, 160, fmin, fmax, model=model, return_periodicity=True,
                                    decoder=torchcrepe.decode.viterbi, batch_size=512, device="cpu",
                                    pad=True)
    per = torchcrepe.filter.median(per, 3)
    pitch = pitch[0].numpy(); per = per[0].numpy()
    t = np.arange(len(pitch)) * 0.01
    return t, pitch, per, per >= 0.21   # 0.21 = threshold suggested in the torchcrepe README


def crepe_tiny(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    return _torchcrepe(x, "tiny", fmin, fmax)


def crepe_full(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    return _torchcrepe(x, "full", fmin, fmax)


def pesto_(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import torch, pesto
    from pesto.utils import reduce_activations
    key = ("pesto",)
    if key not in _cache:
        m = pesto.load_model("mir-1k_g7", step_size=10.0, sampling_rate=SR)
        m.eval()
        bins = 128 * m.bins_per_semitone
        hz = 440.0 * 2.0 ** ((torch.arange(bins) / m.bins_per_semitone - 69.0) / 12.0)
        _cache[key] = (m, hz)
    m, hz = _cache[key]
    band = (hz >= fmin) & (hz <= fmax)
    with torch.inference_mode():
        _, conf, _, act = m(torch.from_numpy(x), sr=SR, convert_to_freq=False, return_activations=True)
        semis = reduce_activations(act * band, reduction="alwa")
    f0 = 440.0 * 2.0 ** ((semis.numpy() - 69.0) / 12.0)
    conf = conf.numpy()
    t = np.arange(len(f0)) * 0.01
    return t, f0, conf, conf >= 0.5


def swiftf0(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    from swift_f0 import SwiftF0
    key = ("swift", int(os.environ.get("BENCH_THREADS", "0")))
    if key not in _cache:
        th = key[1] or None
        _cache[key] = SwiftF0(threads=th)
    det = _cache[key]
    fmax = min(fmax, 2093.75); fmin = max(fmin, 46.875)
    r = det.detect(x, SR, fmin, fmax)
    f0 = np.nan_to_num(np.asarray(r.pitch_hz, dtype=float))
    c = np.asarray(r.confidence, dtype=float)
    return np.asarray(r.timestamps), f0, c, c >= 0.5   # 0.5 = documented voicing threshold


def fcpe(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import torch
    from torchfcpe import spawn_bundled_infer_model
    if "fcpe" not in _cache:
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            _cache["fcpe"] = spawn_bundled_infer_model(device="cpu")
    m = _cache["fcpe"]
    hz = 10.0 * 2.0 ** (m.model.cent_table / 1200.0)
    band = (hz >= fmin) & (hz <= fmax)
    msr, mhop = m.get_model_sr(), m.get_hop_size()
    xa = _rs(x, SR, msr)
    with torch.inference_mode():
        mel = m.wav2mel(torch.from_numpy(np.ascontiguousarray(xa))[None, :, None], msr)
        lat = m.model(mel) * band
        cents = m.model.latent2cents_local_decoder(lat, mask=False)
        f0 = m.model.cent_to_f0(cents)[0, :, 0].numpy()
        conf = lat.amax(dim=-1)[0].numpy()
    t = np.arange(len(f0)) * (mhop / msr)
    return t, f0, conf, conf >= 0.05   # FCPE default threshold 0.006 is on a different scale; see notes


def rmvpe(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import torch
    import rmvpe_model as R
    if "rmvpe" not in _cache:
        m = R.E2E0()
        sd = torch.load(str(R.MODEL_PATH), map_location="cpu")
        m.load_state_dict(sd, strict=False)
        _cache["rmvpe"] = m.eval()
    m = _cache["rmvpe"]
    with torch.inference_mode():
        sal = m(torch.from_numpy(x)).squeeze(0).numpy()
    hz = 10.0 * 2.0 ** (R.CENTS_MAPPING / 1200.0)
    sal = np.where((hz >= fmin) & (hz <= fmax), sal, 0.0)
    cents = R.to_local_average_cents(sal)
    f0 = np.where(cents != 0, 10.0 * 2.0 ** (cents / 1200.0), 0.0)
    conf = sal.max(axis=1)
    t = np.arange(len(f0)) * 0.01
    return t, f0, conf, conf >= 0.03   # 0.03 = RVC's default RMVPE threshold


def penn_(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    import torch, penn
    a = torch.from_numpy(x)[None]
    pitch, per = penn.from_audio(a, SR, hopsize=0.01, fmin=fmin, fmax=fmax, batch_size=512,
                                 center="half-hop", gpu=None)
    pitch = pitch[0].numpy(); per = per[0].numpy()
    t = np.arange(len(pitch)) * 0.01
    return t, pitch, per, per >= 0.065   # PENN README suggests ~0.065 for FCNF0++ (see notes)


def basicpitch_contour(x, fmin=FMIN_DEFAULT, fmax=FMAX_DEFAULT):
    """f0 from Basic Pitch's 'contour' head (3 bins/semitone, 27.5 Hz base) via ONNX."""
    import tempfile, soundfile as sf
    from basic_pitch import FilenameSuffix, build_icassp_2022_model_path
    from basic_pitch.inference import Model, run_inference
    if "bp" not in _cache:
        _cache["bp"] = Model(build_icassp_2022_model_path(FilenameSuffix.onnx))
    m = _cache["bp"]
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as fh:
        p = fh.name
    try:
        sf.write(p, x, SR, subtype="FLOAT")
        out = run_inference(p, m)
    finally:
        os.unlink(p)
    cont = out["contour"]  # frames x 264
    freqs = 27.5 * 2.0 ** (np.arange(cont.shape[1]) / 36.0)
    cont = cont * ((freqs >= fmin) & (freqs <= fmax))
    idx = cont.argmax(axis=1)
    conf = cont[np.arange(len(idx)), idx]
    # local weighted average in log-frequency around the peak
    lo = np.clip(idx - 2, 0, cont.shape[1] - 1); hi = np.clip(idx + 3, 0, cont.shape[1])
    cents = np.zeros(len(idx))
    logf = 1200 * np.log2(freqs / 10.0)
    for i in range(len(idx)):
        w = cont[i, lo[i]:hi[i]]
        cents[i] = (w * logf[lo[i]:hi[i]]).sum() / max(w.sum(), 1e-9)
    f0 = 10.0 * 2.0 ** (cents / 1200.0)
    from basic_pitch.note_creation import model_frames_to_time
    t = model_frames_to_time(len(f0)) + 0.01075  # windowed time axis + content delay (as in pitch-benchmark)
    return t, f0, conf, conf >= 0.3


REGISTRY = {
    "pyin": pyin, "yin": yin, "harvest": harvest, "dio": dio, "praat": praat,
    "swipe": swipe, "rapt": rapt,
    "crepe_tiny": crepe_tiny, "crepe_full": crepe_full, "pesto": pesto_, "swiftf0": swiftf0,
    "fcpe": fcpe, "rmvpe": rmvpe, "penn": penn_, "basicpitch": basicpitch_contour,
}
