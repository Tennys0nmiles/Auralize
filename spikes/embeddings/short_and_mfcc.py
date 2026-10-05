import onnxruntime as ort, numpy as np, time
so=ort.SessionOptions(); so.intra_op_num_threads=4
s=ort.InferenceSession('/mnt/data/Auralize/models/emb/ced-tiny/model.onnx', so, providers=['CPUExecutionProvider'])
for n in [1600, 3200, 4000, 8000]:
    try:
        x=(np.random.randn(1,n)*0.1).astype(np.float32)
        out=s.run(None,{'waveform':x})[0]
        print('ced-tiny ok for', n/16000, 's ->', out.shape)
    except Exception as e:
        print('ced-tiny FAIL for', n/16000, 's:', str(e)[:200])
# numpy log-mel + MFCC + simple descriptors baseline
def mel_fb(sr,n_fft,n_mels,fmin=0,fmax=None):
    fmax=fmax or sr/2
    hz2mel=lambda f:2595*np.log10(1+f/700); mel2hz=lambda m:700*(10**(m/2595)-1)
    mels=np.linspace(hz2mel(fmin),hz2mel(fmax),n_mels+2); hz=mel2hz(mels)
    bins=np.fft.rfftfreq(n_fft,1/sr); fb=np.zeros((n_mels,len(bins)),np.float32)
    for i in range(n_mels):
        l,c,r=hz[i],hz[i+1],hz[i+2]
        fb[i]=np.clip(np.minimum((bins-l)/(c-l),(r-bins)/(r-c)),0,None)
    return fb
sr=44100; n_fft=2048; hop=512; fb=mel_fb(sr,n_fft,64)
import math
D=np.cos(np.pi/64*(np.arange(64)[:,None]+0.5)*np.arange(20)[None,:]).astype(np.float32)
win=np.hanning(n_fft).astype(np.float32)
def feats(y):
    nfr=1+(len(y)-n_fft)//hop
    idx=np.arange(n_fft)[None,:]+hop*np.arange(nfr)[:,None]
    S=np.abs(np.fft.rfft(y[idx]*win,axis=1))**2
    M=np.log(S@fb.T+1e-10); mf=M@D
    freqs=np.fft.rfftfreq(n_fft,1/sr)
    cent=(S@freqs)/(S.sum(1)+1e-10); rms=np.sqrt(S.mean(1))
    flat=np.exp(np.log(S+1e-10).mean(1))/(S.mean(1)+1e-10)
    return np.concatenate([mf.mean(0),mf.std(0),[cent.mean(),cent.std(),flat.mean()]]), mf, cent, rms
for secs in [1,5]:
    y=(np.random.randn(sr*secs)*0.1).astype(np.float32)
    for _ in range(3): feats(y)
    ts=[]
    for _ in range(50):
        t=time.perf_counter(); feats(y); ts.append(time.perf_counter()-t)
    print(f'numpy STFT+64-mel+20 MFCC+centroid/flatness/RMS @44.1k, {secs}s: median {np.median(ts)*1000:.2f} ms')
