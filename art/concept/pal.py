"""機体ごとの色。質感の名前は art/robot/kit.py の MATS と同じ。"""
NAMES = ['white', 'ink', 'accent', 'dark', 'gun', 'steel', 'glow', 'black', 'glass', 'hot', 'grey', 'ink2']
_B = dict(dark='#3a3e4a', gun='#7a8292', steel='#c3cad6', black='#16171e', glass='#171b28')
_F = dict(dark='#33363f', gun='#6d7482', steel='#b9c0cc', black='#101218', glass='#141821', glow='#25e08a', hot='#b8ffdc')
PAL = dict(
    alto={**_B, **dict(white='#e9ecf1', ink='#2a2d38', accent='#ff7a1f', glow='#35c2ff', hot='#9fe6ff', grey='#a9b0bd', ink2='#4b505e')},
    dorga={**_B, **dict(white='#5f6875', ink='#2b2e36', accent='#ff6a1a', glow='#ff5a24', hot='#ffc27a', grey='#e3e0d8', ink2='#434954')},
    rapina={**_B, **dict(white='#2f5fd0', ink='#e4e8f0', accent='#ff3d6e', glow='#ff4b7d', hot='#ffb0c8', grey='#1c3a8e', ink2='#8b95ab')},
    cano={**_B, **dict(white='#ece5d5', ink='#1d6b69', accent='#f29a1f', glow='#ffb83d', hot='#ffe2a0', grey='#b9b3a4', ink2='#2f8f88')},
    # 敵。暗い鋼に1色だけ。核の緑は全員共通
    valg={**_F, **dict(white='#5d6677', ink='#262a34', accent='#c8963c', grey='#c3c8d1', ink2='#5a3f96')},
    rin={**_F, **dict(white='#3a3f4c', ink='#cf3f28', accent='#e6cf9c', grey='#d5d9e0', ink2='#93271f')},
    oldo={**_F, **dict(white='#968c79', ink='#35312f', accent='#d08a2a', grey='#d8d0be', ink2='#6b6254')})
