// 探针 5：用 --input 直接传文本，拿 phoneme_ids
const path = require('path');
const DIR = path.join(__dirname, '..', 'docs', 'tts');
const createPiperPhonemize = require(path.join(DIR, 'piper_phonemize.js'));

(async () => {
  const got = [];
  const input = JSON.stringify([{ text: 'OSPF 是一种链路状态路由协议。' }]);
  const mod = await createPiperPhonemize({
    print: (d) => got.push(JSON.parse(d)),
    printErr: (m) => { if (!/^(W:|E:)/.test(m)) got.push({ err: m.slice(0, 200) }); },
    locateFile: (u) => path.join(DIR, u.endsWith('.wasm') ? 'piper_phonemize.wasm' : u),
  });
  let code = 'ok';
  try {
    mod.callMain(['-l', 'cmn', '--input', input, '--espeak_data', '/espeak-ng-data']);
  } catch (e) { code = 'throw:' + (e && e.status !== undefined ? e.status : String(e)); }
  console.log('code', code, 'items', got.length);
  const first = got[0] || {};
  console.log('ids_len', (first.phoneme_ids || []).length);
  console.log('ids_head', (first.phoneme_ids || []).slice(0, 30).join(','));
  if (first.err) console.log('err', first.err);
})();
