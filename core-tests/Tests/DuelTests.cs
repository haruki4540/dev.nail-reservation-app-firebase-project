using Replobo.Core;
using Xunit;

public class DuelTests
{
    static DuelSim New(MechBuild b = null, int seed = 1, FoeSpec foe = null, DuelCarry carry = null) => new DuelSim(b ?? MechBuild.Pure(Frame.Std), foe ?? FoeSpec.Valg(), seed, null, carry);

    /// <summary>条件が合うまで進める。操作は act で決める。</summary>
    static bool Until(DuelSim s, Func<DuelSim, bool> stop, Func<DuelSim, DuelInput> act = null, float seconds = 30)
    {
        for (int i = 0; i < seconds * 60 && !s.Finished; i++) { s.Step(act?.Invoke(s) ?? default); if (stop(s)) return true; }
        return stop(s);
    }

    static bool Saw(DuelSim s, DuelEventType t) => s.Events.Any(e => e.Type == t);

    [Fact]
    public void 斬りボタンだけで四段目までつながる()
    {
        var s = New(); var moves = new List<Move>();
        Until(s, x => moves.Count >= 4, x => { foreach (var e in x.Events) if (e.Type == DuelEventType.Swing) moves.Add(e.Move); return new DuelInput { Light = true }; }, 5);
        Assert.Equal(new[] { Move.Slash1, Move.Slash2, Move.Slash3, Move.Slash4 }, moves.Take(4));
    }

    [Theory]
    [InlineData(ComboStage.Light1, AttackButton.Heavy, Move.Rising)]
    [InlineData(ComboStage.Light2, AttackButton.Heavy, Move.Spin)]
    [InlineData(ComboStage.Light3, AttackButton.Heavy, Move.Thrust)]
    [InlineData(ComboStage.Rising, AttackButton.Heavy, Move.Slam)]
    [InlineData(ComboStage.Rising, AttackButton.Light, Move.Slash1)]
    [InlineData(ComboStage.Light2, AttackButton.Shot, Move.PointBlank)]
    public void 派生技が出る(ComboStage stage, AttackButton button, Move want)
    {
        Assert.True(Combo.TryNext(stage, button, out var got, out _));
        Assert.Equal(want, got);
    }

    [Fact]
    public void 締めの技からはつながらない() => Assert.False(Combo.TryNext(ComboStage.End, AttackButton.Light, out _, out _));

    [Fact]
    public void 当たる直前のパリィは成功し崩し値がたまる()
    {
        // 敵の弾でもゲージが少し増えるので、弾いた瞬間の増え方だけを見る
        var s = New(); float before = 0;
        Assert.True(Until(s, x => Saw(x, DuelEventType.Parried), x => { before = x.Gauge; return new DuelInput { Parry = x.TimeToImpact >= 0 && x.TimeToImpact < .1f }; }));
        Assert.Equal(1, s.Parries); Assert.Equal(26, s.Poise); Assert.Equal(HeroState.ParryHit, s.State); Assert.Equal(8, s.Gauge - before, .001f);
    }

    [Fact]
    public void 早すぎるパリィは失敗して少しだけ減る()
    {
        var s = New(); bool pressed = false; float before = 0;
        // 受付は0.24秒。0.35秒前に1回だけ押す
        Assert.True(Until(s, x => Saw(x, DuelEventType.ParryTooEarly), x => { before = x.Hp; bool p = !pressed && x.TimeToImpact >= 0 && x.TimeToImpact < .35f; pressed |= p; return new DuelInput { Parry = p }; }));
        Assert.Equal(4, before - s.Hp, .001f); Assert.Equal(0, s.Parries); Assert.True(s.TookDamage);
    }

    [Fact]
    public void 何もしなければダメージを受ける()
    {
        var s = New();
        Assert.True(Until(s, x => x.State == HeroState.Hurt));
        Assert.True(s.Hp < 100); Assert.True(s.TookDamage);
    }

    [Fact]
    public void 赤い攻撃は弾けず回避はできる()
    {
        FoeSpec Red() => new FoeSpec { Floor = 2, Patterns = new[] { new[] { FoeAttack.Red } } };
        var s = New(foe: Red());
        Assert.True(Until(s, x => x.State == HeroState.Hurt, x => new DuelInput { Parry = x.TimeToImpact >= 0 && x.TimeToImpact < .1f }));
        Assert.Equal(0, s.Parries);
        s = New(foe: Red());
        Assert.True(Until(s, x => Saw(x, DuelEventType.Dodged), x => new DuelInput { Dodge = x.TimeToImpact >= 0 && x.TimeToImpact < .2f }));
        Assert.Equal(1, s.Dodges); Assert.NotEqual(HeroState.Hurt, s.State);
    }

    [Fact]
    public void パリィ4回で体勢が崩れダメージが増える()
    {
        var s = New();
        float normal = s.SlashDamage(Move.Heavy, HitSource.Hero);
        var foe = new FoeSpec { Floor = 2, Patterns = new[] { new[] { FoeAttack.Slash1 } } };
        s = New(foe: foe);
        Assert.True(Until(s, x => Saw(x, DuelEventType.FoeStunned), x => new DuelInput { Parry = x.TimeToImpact >= 0 && x.TimeToImpact < .1f }, 60));
        Assert.Equal(4, s.Parries); Assert.Equal(FoeState.Stunned, s.FoeMode);
        Assert.Equal(normal * 1.8f, s.SlashDamage(Move.Heavy, HitSource.Hero), .001f);
    }

    static DuelCarry Broken(params BodyPart[] broken)
    {
        var p = new PartHealth(new float[] { 18, 24, 24, 28, 22 });
        foreach (var b in broken) p.Damage(b, 999);
        return new DuelCarry { Parts = p };
    }

    [Fact]
    public void 左腕が壊れると射撃できない()
    {
        var shoot = new DuelInput { Shoot = true, ShootPressed = true };
        var ok = New(); bool fired = Until(ok, x => x.HeroShots.Count > 0, _ => shoot, 1);
        Assert.True(fired);
        var s = New(carry: Broken(BodyPart.LeftArm));
        Assert.False(s.CanShoot);
        Assert.False(Until(s, x => x.HeroShots.Count > 0, _ => shoot, 2));
        // 連続技の途中の零距離砲も出ない
        Assert.False(Until(s, x => x.CurrentMove == Move.PointBlank, x => new DuelInput { Light = x.State == HeroState.Idle, ShootPressed = true }, 3));
        Assert.True(Until(New(), x => x.CurrentMove == Move.PointBlank, x => new DuelInput { Light = x.State == HeroState.Idle, ShootPressed = true }, 3));
    }

    [Fact]
    public void 自機の部位が壊れると弱くなる()
    {
        var full = New(); float d = full.SlashDamage(Move.Heavy, HitSource.Hero);
        Assert.Equal(d * .78f, New(carry: Broken(BodyPart.RightArm)).SlashDamage(Move.Heavy, HitSource.Hero), .001f);
        Assert.Equal(d * .78f * .62f, New(carry: Broken(BodyPart.LeftArm, BodyPart.RightArm)).SlashDamage(Move.Heavy, HitSource.Hero), .001f);
        Assert.Equal(full.ParryWindow - .05f, New(carry: Broken(BodyPart.Head)).ParryWindow, .001f);
        var legs = New(carry: Broken(BodyPart.Legs));
        Assert.Equal(.75f, legs.Stats.Move, .001f); Assert.Equal(.7f, legs.Stats.DodgeCooldown, .001f);
    }

    [Fact]
    public void 左腕を壊された敵は撃たない()
    {
        var s = Bot.Play(MechBuild.Pure(Frame.Std), 3); int late = 0;
        var sim = new DuelSim(MechBuild.Pure(Frame.Std), new FoeSpec { PartHp = new float[] { 330, 1, 460, 400, 340 }, Hp = 9999 }, 5); var bot = new Bot(); bool broken = false;
        while (!sim.Finished && sim.Time < 60)
        {
            sim.Step(bot.Next(sim));
            if (broken && sim.Events.Any(e => e.Type is DuelEventType.FoeShot or DuelEventType.FoeBeam)) late++;
            broken = sim.FoeParts.IsBroken(BodyPart.LeftArm);
        }
        Assert.True(broken); Assert.Equal(0, late); Assert.True(s.Finished);
    }

    [Fact]
    public void 斬った直後にレプリカを呼ぶと共鳴する()
    {
        // 自分の斬りとレプリカの斬りが重なるように、呼んだ後も斬り続ける
        int n = 0;
        for (int seed = 1; seed <= 10; seed++)
        {
            var s = New(seed: seed); int t = 0;
            Until(s, x => x.Resonances > 0, x => { t++; return new DuelInput { Light = t % 10 == 0, Replica = t == 100 }; }, 8);
            if (s.Resonances > 0) n++;
        }
        Assert.True(n >= 8, $"10回中{n}回");
    }

    [Theory]
    [InlineData(Frame.Std)] [InlineData(Frame.Heavy)] [InlineData(Frame.Swift)] [InlineData(Frame.Gunner)]
    public void 必殺技が最後まで動く(Frame f)
    {
        var s = New(MechBuild.Pure(f), carry: new DuelCarry { Gauge = 100 });
        s.Step(new DuelInput { Ultimate = true });
        Assert.Equal(HeroState.Ultimate, s.State);
        Assert.True(Until(s, x => x.State != HeroState.Ultimate, null, 4));
        Assert.InRange(s.FoeMaxHp - s.FoeHp, 250, 700);
        Assert.Equal(100, s.Hp);
        Assert.False(float.IsNaN(s.HeroPos.Length));
    }

    [Fact]
    public void 同じ種と操作なら結果も同じ()
    {
        string Log(int seed) { var t = new System.Text.StringBuilder(); Bot.Play(MechBuild.Pure(Frame.Std), seed, 60, s => t.Append(s.HeroPos).Append(s.FoePos).Append(s.FoeHp).Append(s.Hp)); return t.ToString(); }
        Assert.Equal(Log(7), Log(7));
        Assert.NotEqual(Log(7), Log(8));
    }

    [Fact]
    public void 相手の体力は次へ持ち越さず自機の状態は持ち越す()
    {
        var a = New(carry: Broken(BodyPart.Head)); a.Step(default);
        var c = a.Carry(); c.Hp = 55; c.Gauge = 40; c.Replicas = 1;
        var b = New(carry: c);
        Assert.Equal(55, b.Hp); Assert.Equal(40, b.Gauge); Assert.Equal(1, b.Replicas);
        Assert.True(b.HeroParts.IsBroken(BodyPart.Head)); Assert.Equal(b.FoeMaxHp, b.FoeHp);
    }

    [Fact]
    public void 時間を遅くしても進むコマ数は飛ばない()
    {
        var c = new SlowClock { GameSpeed = 1 }; int n = 0;
        for (int i = 0; i < 120; i++) n += c.Advance(1f / 60);
        Assert.InRange(n, 119, 120);
        c.Read(new List<DuelEvent> { new DuelEvent { Type = DuelEventType.HitStop, Value = .2f, Scale = .05f } });
        n = 0; for (int i = 0; i < 12; i++) n += c.Advance(1f / 60);
        Assert.InRange(n, 0, 1);
        Assert.InRange(c.Advance(1f), 0, 4);
    }

    [Fact]
    public void 左腕を壊された敵も攻撃は続ける()
    {
        // 敵の連射の途中で必殺技を当て、その間に左腕を壊す
        int tried = 0;
        for (int seed = 1; seed <= 30; seed++)
        {
            var s = New(seed: seed, foe: new FoeSpec { PartHp = new float[] { 9999, 1, 9999, 9999, 9999 } }, carry: new DuelCarry { Gauge = 100 });
            Assert.True(Until(s, x => Saw(x, DuelEventType.FoeShot)));
            s.Step(new DuelInput { Ultimate = true });
            Until(s, x => x.State != HeroState.Ultimate, null, 5);
            if (!s.FoeParts.IsBroken(BodyPart.LeftArm)) continue;
            tried++;
            Assert.True(Until(s, x => Saw(x, DuelEventType.FoeTell), null, 10), $"種{seed}: 敵が攻撃しなくなった");
        }
        Assert.True(tried >= 10, $"試せたのは{tried}回");
    }

    [Fact]
    public void 端に押し込んでも斬り込みが届く()
    {
        var s = New(foe: new FoeSpec { Hp = 1e6f }); int far = 0, worst = 0;
        for (int i = 0; i < 60 * 60 && !s.Finished; i++)
        {
            s.Step(new DuelInput { Light = i % 13 == 0, Heavy = i % 39 == 0, Parry = s.TimeToImpact >= 0 && s.TimeToImpact < .09f });
            far = s.State == HeroState.Dash ? far + 1 : 0; worst = Math.Max(worst, far);
        }
        Assert.True(worst < 50, $"{worst}コマ走り続けた");
    }
}
