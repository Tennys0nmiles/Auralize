import os, sys, time, json, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/mnt/data/Auralize/ext/notes-bench/pypYIN/src')
sys.path.insert(0, '/mnt/data/Auralize/ext/notes-bench')
import numpy as np, essentia.standard as ess
import pYINmain
def pyin_notes(path, sens=0.7, prune=0.1, lowAmp=0.25):
    fs, frameSize, hop = 44100, 2048, 256
    inst = pYINmain.PyinMain()
    inst.initialise(channels=1, inputSampleRate=fs, stepSize=hop, blockSize=frameSize, lowAmp=lowAmp, onsetSensitivity=sens, pruneThresh=prune)
    audio = ess.MonoLoader(filename=path, sampleRate=fs)()
    for frame in ess.FrameGenerator(audio, frameSize=frameSize, hopSize=hop):
        inst.process(frame)
    mp = inst.getSmoothedPitchTrack()
    out = inst.getRemainingFeatures(mp)
    frames = getattr(out, 'm_oNoteFrames', [])
    return [(a * hop / fs, b * hop / fs, int(round(p)), 1.0) for a, b, p in frames]
if __name__ == '__main__':
    t = time.perf_counter(); n = pyin_notes(sys.argv[1]); print(len(n), 'notes', round(time.perf_counter() - t, 1), 's'); print(n[:6])
