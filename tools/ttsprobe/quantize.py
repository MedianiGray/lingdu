"""把 piper 中文模型量化成 int8，供浏览器端 ort-wasm 用（体积小、推理快）。
用法: python -X utf8 tools/ttsprobe/quantize.py
产出: docs/tts/zh_CN-huayan-medium.q8.onnx
"""
import os, time
from onnxruntime.quantization import quantize_dynamic, QuantType

ROOT = r'I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub'
SRC = os.path.join(ROOT, 'docs', 'tts', 'zh_CN-huayan-medium.onnx')
DST = os.path.join(ROOT, 'docs', 'tts', 'zh_CN-huayan-medium.q8.onnx')

t0 = time.time()
quantize_dynamic(SRC, DST, weight_type=QuantType.QInt8, per_channel=False, reduce_range=False)
print('done', round(time.time() - t0, 1), 's', os.path.getsize(SRC) // 1024 // 1024, 'MB ->', os.path.getsize(DST) // 1024 // 1024, 'MB')
