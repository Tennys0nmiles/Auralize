import onnxruntime as ort, numpy as np, time, os, sys, json
base='/mnt/data/Auralize/models/emb'
def bench(sess, feeds, n=20, warm=3):
    for _ in range(warm): sess.run(None, feeds)
    ts=[]
    for _ in range(n):
        t=time.perf_counter(); sess.run(None, feeds); ts.append(time.perf_counter()-t)
    ts=np.array(ts)*1000
    return float(np.median(ts)), float(np.percentile(ts,90))
res=[]
for threads in [int(x) for x in sys.argv[1:]] or [4]:
    so=ort.SessionOptions(); so.intra_op_num_threads=threads; so.inter_op_num_threads=1
    so.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    for m in ['ced-tiny','ced-mini','ced-small','ced-base']:
        s=ort.InferenceSession(f'{base}/{m}/model.onnx', so, providers=['CPUExecutionProvider'])
        for secs,bs in [(1,1),(5,1),(10,1),(1,16)]:
            x=(np.random.randn(bs,16000*secs)*0.1).astype(np.float32)
            med,p90=bench(s,{'waveform':x}, n=10 if m=='ced-base' else 20)
            res.append((threads,m,secs,bs,med,p90))
            print(f'thr={threads} {m:10s} {secs:2d}s x{bs:<2d} median {med:8.1f} ms  p90 {p90:8.1f} ms', flush=True)
    for f in ['audio_model_quantized.onnx','audio_model.onnx']:
        s=ort.InferenceSession(f'{base}/clap-htsat-unfused/{f}', so, providers=['CPUExecutionProvider'])
        for bs in [1,8]:
            x=np.random.randn(bs,1,1001,64).astype(np.float32)
            med,p90=bench(s,{'input_features':x}, n=10)
            res.append((threads,'clap-'+f,10,bs,med,p90))
            print(f'thr={threads} CLAP {f:28s} 10s-window x{bs:<2d} median {med:8.1f} ms  p90 {p90:8.1f} ms', flush=True)
json.dump(res, open(f'{base}/bench/results_{"_".join(sys.argv[1:]) or "4"}.json','w'))
