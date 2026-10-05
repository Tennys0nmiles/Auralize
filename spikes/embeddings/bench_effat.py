import os, sys, time, numpy as np, torch
os.environ['TORCH_HOME']='/mnt/data/Auralize/models/emb/torchhub'
sys.path.insert(0,'/mnt/data/Auralize/models/emb/EfficientAT')
torch.set_num_threads(4)
from models.mn.model import get_model as get_mn
from models.dymn.model import get_model as get_dymn
from models.preprocess import AugmentMelSTFT
import onnxruntime as ort
mel=AugmentMelSTFT(n_mels=128, sr=32000, win_length=800, hopsize=320).eval()
def tm(f, n=20, warm=3):
    for _ in range(warm): f()
    ts=[]
    for _ in range(n):
        t=time.perf_counter(); f(); ts.append(time.perf_counter()-t)
    return np.median(ts)*1000
for name in ['mn04_as','mn10_as','dymn04_as','dymn10_as']:
    if name.startswith('dymn'): model=get_dymn(pretrained_name=name, width_mult=float(name[4:6])/10)
    else: model=get_mn(pretrained_name=name, width_mult=float(name[2:4])/10)
    model.eval()
    nparam=sum(p.numel() for p in model.parameters())/1e6
    for secs in [1,5]:
        wav=torch.randn(1,32000*secs)*0.1
        with torch.no_grad():
            spec=mel(wav).unsqueeze(1)
            out=model(spec)
            emb=out[1] if isinstance(out,tuple) else out
            t_mel=tm(lambda: mel(wav))
            t_net=tm(lambda: model(spec))
        print(f'{name:10s} {nparam:5.2f}M params, {secs}s: torch mel {t_mel:6.2f} ms, torch CNN {t_net:7.2f} ms, emb dim {tuple(emb.shape)}', flush=True)
    # ONNX export of CNN (mel input) with dynamic time axis
    onnx_path=f'/mnt/data/Auralize/models/emb/bench/{name}.onnx'
    try:
        spec=mel(torch.randn(1,32000*5)*0.1).unsqueeze(1)
        torch.onnx.export(model, spec, onnx_path, input_names=['mel'], output_names=['logits','embedding'],
                          dynamic_axes={'mel':{0:'b',3:'t'}}, opset_version=17, dynamo=False)
        so=ort.SessionOptions(); so.intra_op_num_threads=4
        s=ort.InferenceSession(onnx_path, so, providers=['CPUExecutionProvider'])
        for secs in [1,5]:
            sp=mel(torch.randn(1,32000*secs)*0.1).unsqueeze(1).numpy()
            t=tm(lambda: s.run(None,{'mel':sp}))
            o=s.run(None,{'mel':sp})
            print(f'   ONNX {name} {secs}s: {t:6.2f} ms  outputs {[x.shape for x in o]}  file {os.path.getsize(onnx_path)/1e6:.1f} MB', flush=True)
        sp=mel(torch.randn(16,32000)*0.1).unsqueeze(1).numpy()
        print(f'   ONNX {name} 1s x16 batch: {tm(lambda: s.run(None,{"mel":sp})):6.2f} ms', flush=True)
    except Exception as e:
        print('   ONNX export/run failed:', repr(e)[:300])
