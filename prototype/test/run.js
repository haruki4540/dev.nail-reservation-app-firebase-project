// stage1.html の動作確認。使い方は docs/handoff.md
//   node prototype/test/run.js shots   … 4機の格納庫(人型・飛行形態)を撮影
//   node prototype/test/run.js boss    … 4機それぞれでボス戦を自動操縦し、撃破時間を出す
//   node prototype/test/run.js full    … 飛行から撃破まで通しで自動操縦する
//   node prototype/test/run.js idle    … 何もせずに放置し、ボス戦では撃破され、飛行では被弾するか
// 引数の後ろに幅と高さを付けられる(例: shots 390 780)。画像は prototype/test/out/ に出る
// playwright が必要。CDNに届かない環境では、環境変数 THREE_JS に three@0.160.0 の three.min.js の場所を渡す
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [job = 'boss', w, h] = process.argv.slice(2), light = job !== 'shots';
const size = { width: +w || (light ? 200 : 844), height: +h || (light ? 140 : 390) };
const out = path.join(__dirname, 'out');
const TYPES = ['std', 'heavy', 'swift', 'gunner'];
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: size });
  let bad = 0;
  p.on('pageerror', e => { bad++; console.log('ERR', e.stack.slice(0, 600)); });
  // __test を立てると自動の描画ループが止まり、__g.tick で時間を進められる
  await p.addInitScript(() => { window.__test = 1; });
  if (process.env.THREE_JS) await p.route('**/three.min.js', r => r.fulfill({ body: fs.readFileSync(process.env.THREE_JS, 'utf8'), contentType: 'text/javascript' }));
  await p.goto('file://' + path.join(__dirname, '../stage1.html'));
  await p.waitForFunction(() => window.__g, null, { timeout: 50000 });
  const setType = bd => p.evaluate(bd => { Object.assign(__g.HG.m[0], { hh: bd, bd, am: bd, lg: bd, sw: 'std', gn: 'rapid', ar: '0', wn: 'std', hd: 'blade', cp: 'pry' }); __g.HG.cur = 0; __g.rebuild(); }, bd);
  // 最大 max 秒ぶん進める。結果画面が出たら止まる。auto が偽なら操作しない
  const play = (max, auto = true) => p.evaluate(([max, auto]) => {
    const g = __g, T = i => { g.press(i); g.release(i); }, seq = [0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 4];
    window.N = window.N || 0;
    for (let i = 0; i < max * 60; i++) {
      const s = g.s, G = s.G; N++;
      if (s.st === 'end') break;
      if (auto && s.st === 'fly') {
        const q = s.pl.q.clone().invert(); let t = null, m = 1e9;
        for (const e of s.en) { const d = e.p.distanceTo(s.pl.p); if (d < m) { m = d; t = e; } }
        if (t) { const v = t.p.clone().sub(s.pl.p).applyQuaternion(q), c = x => Math.max(-1, Math.min(1, x)); g.inp.x = c(v.z > 0 ? (v.x < 0 ? -1 : 1) : v.x / -v.z * 3); g.inp.y = c(v.y / Math.abs(v.z || 1) * 3); }
        g.inp.h[0] = 1; if (N % 150 === 0) g.press(1); if (N % 150 === 45) g.release(1);
        if (s.eb.some(b => b.p.distanceTo(s.pl.p) < 7)) T(3); if (N % 500 === 300) T(5);
      } else if (auto && s.st === 'duel') {
        g.inp.x = g.inp.y = 0;
        if (G.cue) { if (G.cue.red) { if (G.cue.l < .2) T(3); } else if (G.cue.l < .09) T(2); }
        else if (G.e === 'beam') { g.inp.x = 1; if (N % 30 === 0) T(3); }
        else if (!['tell', 'rush', 'roar'].includes(G.e) && N % 13 === 0) { window.K = ((window.K ?? -1) + 1) % seq.length; T(seq[K]); }
        if (N % 260 === 200) T(5); if (G.ug >= 100) T(6);
      }
      g.tick(1 / 60);
    }
    const s = g.s, G = s.G; return { st: s.st, 秒: +G.t.toFixed(1), 自機HP: Math.round(G.hp), 敵HP: Math.round(G.eh), 撃墜: G.kills, スコア: Math.round(G.score), 壊した部位: G.nb, 自機の大破: G.mb || 0 };
  }, [max, auto]);
  const until = async (n, auto) => { let r; for (let i = 0; i < n; i++) { r = await play(20, auto); if (r.st === 'end') break; } return r; };
  if (job === 'shots') {
    fs.mkdirSync(out, { recursive: true });
    for (const t of TYPES) for (const f of [0, 1]) {
      await setType(t);
      await p.evaluate(f => { __g.hangar(); if (f) document.querySelector('#hmor').click(); for (let i = 0; i < 100; i++) __g.tick(1 / 60); __g.hYaw_(2.65); __g.tick(1 / 600); __g.render(); }, f);
      const n = `${t}_${f ? 'fly' : 'robot'}_${size.width}.png`; await p.screenshot({ path: path.join(out, n) }); console.log(n);
    }
  } else if (job === 'boss') {
    for (const t of TYPES) { await setType(t); await p.evaluate(() => __g.goBoss()); const r = await until(4); if (r.敵HP > 0) bad++; console.log(t, JSON.stringify(r)); }
  } else if (job === 'full') {
    await setType('std'); await p.evaluate(() => __g.go()); const r = await until(8); if (r.敵HP > 0) bad++; console.log(JSON.stringify(r));
  } else if (job === 'idle') {
    for (const f of ['goBoss', 'go']) { await p.evaluate(f => __g[f](), f); const r = await until(8, false); if (f === 'go' ? r.自機HP >= 80 : r.st !== 'end' || r.自機HP > 0) bad++; console.log(f, JSON.stringify(r)); }
  } else throw new Error('shots / boss / full / idle のどれかを指定する');
  await b.close(); console.log(bad ? `失敗 ${bad}件` : '問題なし'); process.exitCode = bad ? 1 : 0;
})().catch(e => { console.error(e); process.exit(1); });
