import onnxruntime as ort, numpy as np, time, torch, sys
sys.path.insert(0,'/mnt/data/Auralize/models/emb/EfficientAT')
import os; os.chdir('/mnt/data/Auralize/models/emb/EfficientAT')
from models.preprocess import AugmentMelSTFT
mel=AugmentMelSTFT(n_mels=128, sr=32000, win_length=800, hopsize=320).eval()
def tm(s,feeds,n=40,warm=5):
    for _ in range(warm): s.run(None,feeds)
    ts=[]
    for _ in range(n):
        t=time.perf_counter(); s.run(None,feeds); ts.append(time.perf_counter()-t)
    return np.median(ts)*1000, np.min(ts)*1000
so=ort.SessionOptions(); so.intra_op_num_threads=4
for name in ['mn04_as','mn10_as']:
    s=ort.InferenceSession(f'/mnt/data/Auralize/models/emb/bench/{name}.onnx', so, providers=['CPUExecutionProvider'])
    for secs in [0.5,1,2,5,10]:
        sp=mel(torch.randn(1,int(32000*secs))*0.1).unsqueeze(1).numpy()
        med,mn=tm(s,{'mel':sp})
        print(f'{name} {secs:4.1f}s mel{tuple(sp.shape)}: median {med:6.2f} ms (min {mn:6.2f})', flush=True)
    sp=mel(torch.randn(16,32000)*0.1).unsqueeze(1).numpy()
    med,mn=tm(s,{'mel':sp},n=20)
    print(f'{name} 1s x16: median {med:6.2f} ms (min {mn:6.2f})')
s=ort.InferenceSession('/mnt/data/Auralize/models/emb/ced-tiny/model.onnx', so, providers=['CPUExecutionProvider'])
for secs in [1,5]:
    med,mn=tm(s,{'waveform':(np.random.randn(1,16000*secs)*0.1).astype(np.float32)})
    print(f'ced-tiny {secs}s: median {med:6.2f} (min {mn:6.2f})')
# mel front-end cost in torch for reference
for secs in [1,5]:
    w=torch.randn(1,32000*secs)*0.1
    ts=[]
    for _ in range(30):
        t=time.perf_counter(); mel(w); ts.append(time.perf_counter()-t)
    print(f'EfficientAT torch mel front-end {secs}s: median {np.median(ts)*1000:.2f} ms')
