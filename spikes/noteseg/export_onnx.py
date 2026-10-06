"""Export a checkpoint to ONNX (as train.py does at the end):  python export_onnx.py CKPT.pt OUT.onnx"""
import sys, torch
from features import BINS
from train import Seg
m = Seg(); m.load_state_dict(torch.load(sys.argv[1], map_location='cpu')); m.eval()
torch.onnx.export(m, torch.zeros(1, 500, BINS), sys.argv[2], input_names=['x'], output_names=['logits'],
                  dynamic_axes={'x': {1: 'T'}, 'logits': {1: 'T'}}, opset_version=17)
print('exported', sys.argv[2])
