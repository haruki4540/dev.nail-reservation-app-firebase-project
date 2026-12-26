// 試作の戦闘の値を書き出す。C#の計算部分(packages/com.replobo.core)と突き合わせるために使う
// 使い方: node prototype/test/values.js > core-tests/Tests/prototype-values.json
const path = require('path'), fs = require('fs'), { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  if (process.env.THREE_JS) await p.route('**/three.min.js', r => r.fulfill({ body: fs.readFileSync(process.env.THREE_JS, 'utf8'), contentType: 'text/javascript' }));
  // 値は関数の中にあるので、読み込む時だけ外から見えるようにする(元のファイルは変えない)
  const html = fs.readFileSync(path.join(__dirname, '../stage1.html'), 'utf8').replace('window.__g={', 'window.__x={CMF,MV,AN,AIM,FPH,PK,UL,SEQ,SEQ2,INV,statOf};window.__g={');
  await p.route('**/stage1.html', r => r.fulfill({ body: html, contentType: 'text/html; charset=utf-8' }));
  await p.goto('file://' + path.join(__dirname, '../stage1.html'));
  await p.waitForFunction(() => window.__x, null, { timeout: 30000 });
  const out = await p.evaluate(() => {
    const { CMF, MV, AN, AIM, FPH, PK, UL, SEQ, SEQ2, INV, statOf } = __x;
    INV.on = 0;
    const F = ['std', 'heavy', 'swift', 'gunner'], moves = {}, stats = [];
    for (const n in MV) { const a = AN[n === 'slam' ? 'hvy' : n]; moves[n] = { damage: MV[n].d, poise: MV[n].po, heavy: !!MV[n].hv, effect: MV[n].fx || '', aim: AIM[n], hits: a.hits, length: a.len }; }
    const add = m => { const t = statOf(m); stats.push({ build: m, dmg: t.dmg, sp: t.sp, po: t.po, rc: t.rc, tw: t.tw || 0, th: t.th || 1, take: t.take, mv: t.mv, dg: t.dg, gx: t.gx, turn: t.turn, fly: t.fly, bst: t.bst, bo: t.bo }); };
    for (const hh of F) for (const bd of F) for (const am of F) for (const lg of F) add({ hh, bd, am, lg, sw: 'std', gn: 'rapid', ar: '0', wn: 'std', cp: 'pry' });
    for (const sw of ['std', 'great', 'twin', 'spear']) for (const ar of ['0', '1', '-1']) for (const wn of ['std', 'wide', 'fast']) add({ hh: 'std', bd: 'heavy', am: 'swift', lg: 'gunner', sw, gn: 'beam', ar, wn, cp: 'pry' });
    const ults = {}; for (const k in UL) { const u = UL[k]; ults[k] = { name: u.n, end: u.end, finishAt: u.f0 || 0, damage: u.d || 70, cuts: (u.us || []).map(c => c[0]) }; }
    return { comfort: CMF, moves, stats, ults, foeParts: PK.map(k => FPH[k]), foeAttacks: ['e1', 'e2', 'et'].map(k => AN[k].hit), patterns: SEQ, patterns2: SEQ2 };
  });
  console.log(JSON.stringify(out)); await b.close();
})();
