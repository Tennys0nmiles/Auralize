import os, sys, json, time
from multiprocessing import Pool
sys.path.insert(0, '/mnt/data/Auralize/ext/notes-bench')
D = '/mnt/data/Auralize/datasets/humtrans/test_subset'
def work(k):
    import io, contextlib
    from run_pyin_notes import pyin_notes
    t = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()):
        n = pyin_notes(f'{D}/wav/{k}.wav')
    return k, n, time.perf_counter() - t
if __name__ == '__main__':
    keys = [l.strip() for l in open(f'{D}/keys.txt')]
    out = {}
    with Pool(6) as p:
        for k, n, dt in p.imap_unordered(work, keys):
            out[k] = {'notes': n, 'sec': dt}
            json.dump(out, open('pyin_notes_raw.json', 'w'))
            print(k, len(n), round(dt, 1), flush=True)
