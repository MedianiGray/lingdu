import json, io, sys, os
p = r'I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub\docs\tts'
for f in ['zh_CN-huayan-x_low.onnx.json', 'zh_CN-huayan-medium.onnx.json']:
    j = json.load(io.open(os.path.join(p, f), encoding='utf-8'))
    keys = list(j.get('phoneme_id_map') or {})
    print(f, 'num_symbols=', j.get('num_symbols'), 'sr=', j['audio']['sample_rate'], 'mapKeys=', len(keys))
    print('  first20=', keys[:20])
