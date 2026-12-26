using System.Text.Json;
using Replobo.Core;
using Xunit;

/// <summary>酔い対策の決まり(docs/comfort.md)を、カメラが守っているか。</summary>
public class ComfortTests
{
    const float Deg = 180 / MathF.PI;

    /// <summary>すれ違いを繰り返す、カメラにとって厳しい動き。</summary>
    static (Vec3 hero, Vec3 foe) Clash(float t) => (
        new Vec3(6 * MathF.Sin(t * 2.1f), 3 * MathF.Max(0, MathF.Sin(t * 3)), 7 * MathF.Cos(t * 1.7f)),
        new Vec3(-5 * MathF.Sin(t * 1.3f), 2 * MathF.Max(0, MathF.Sin(t * 2)), -4 * MathF.Cos(t * 2.3f)));

    static DuelCamera Make(ComfortLevel l) => new() { Settings = ComfortSettings.For(l) };

    [Theory]
    [InlineData(ComfortLevel.Off, 60)] [InlineData(ComfortLevel.Low, 60)] [InlineData(ComfortLevel.High, 60)] [InlineData(ComfortLevel.High, 120)]
    public void すれ違っても上限より速く回らない(ComfortLevel level, int hz)
    {
        var c = Make(level); Vec3 last = default; float max = 0;
        for (int i = 0; i < 30 * hz; i++)
        {
            var (h, f) = Clash((float)i / hz); c.Update(h, f, 1f / hz);
            if (i > 0) max = MathF.Max(max, Comfort.Angle(last, c.Forward) * hz);
            last = c.Forward;
        }
        Assert.InRange(max * Deg, 5, c.Settings.AutoTurn * Deg + .5f);
    }

    [Fact]
    public void コマ数が60でも120でも同じ動きになる()
    {
        DuelCamera a = Make(ComfortLevel.Low), b = Make(ComfortLevel.Low);
        // 自機が横へ回り込んで止まる、ゆるやかな動き
        static Vec3 Hero(float t) { float r = .5f * MathF.Min(t, 2); return new Vec3(10 * MathF.Sin(r), 0, -10 * MathF.Cos(r)); }
        for (int i = 0; i <= 240; i++) a.Update(Hero(i / 60f), Vec3.Zero, 1 / 60f);
        for (int i = 0; i <= 480; i++) b.Update(Hero(i / 120f), Vec3.Zero, 1 / 120f);
        Assert.True(Vec3.Distance(a.Position, b.Position) < .1f, $"{a.Position} {b.Position}");
        Assert.True(Comfort.Angle(a.Forward, b.Forward) * Deg < .5f);
    }

    [Fact]
    public void 小刻みに上下しても画面は揺れない()
    {
        float Swing(ComfortLevel l)
        {
            var c = Make(l); float lo = 1e9f, hi = -1e9f;
            for (int i = 0; i < 600; i++) { float t = i / 60f; c.Update(new Vec3(0, 1 + MathF.Sin(t * 2 * MathF.PI), -9), Vec3.Zero, 1 / 60f); if (i > 120) { lo = MathF.Min(lo, c.Position.Y); hi = MathF.Max(hi, c.Position.Y); } }
            return hi - lo;
        }
        Assert.True(Swing(ComfortLevel.Off) > .8f);
        Assert.True(Swing(ComfortLevel.Low) < .15f, $"{Swing(ComfortLevel.Low)}");
        Assert.True(Swing(ComfortLevel.High) < .15f);
    }

    [Theory]
    [InlineData(ComfortLevel.Low)] [InlineData(ComfortLevel.High)]
    public void 実際の戦いで敵と自機が画面に映り続ける(ComfortLevel level)
    {
        int n = 0, foe = 0, hero = 0;
        for (int seed = 1; seed <= 10; seed++)
        {
            var c = Make(level);
            Bot.Play(MechBuild.Pure(Frame.Std), seed, 200, sim =>
            {
                c.Update(sim.HeroPos, sim.FoePos, DuelSim.Dt);
                n++; if (Seen(c, sim.FoePos)) foe++; if (Seen(c, sim.HeroPos)) hero++;
            });
        }
        Assert.True(n > 60 * 60);
        Assert.True(foe > n * .98f, $"敵 {100f * foe / n:0.0}%"); Assert.True(hero > n * .98f, $"自機 {100f * hero / n:0.0}%");
    }

    /// <summary>縦の画角55度、横長(2.16)の画面に入っているか。</summary>
    static bool Seen(DuelCamera c, Vec3 p)
    {
        Vec3 f = c.Forward, right = new Vec3(f.Z, 0, -f.X).Normalized, v = p - c.Position;
        Vec3 up = new Vec3(f.Y * right.Z - f.Z * right.Y, f.Z * right.X - f.X * right.Z, f.X * right.Y - f.Y * right.X);
        float z = Vec3.Dot(v, f), t = MathF.Tan(27.5f / Deg);
        return z > 0 && MathF.Abs(Vec3.Dot(v, right)) < z * t * 2.16f && MathF.Abs(Vec3.Dot(v, up)) < z * t;
    }

    [Fact]
    public void 見回している間は上限をかけず_真逆を向いても壊れない()
    {
        var c = Make(ComfortLevel.High); c.Update(new Vec3(0, 0, -9), Vec3.Zero, 1 / 60f);
        for (int i = 0; i < 60; i++) c.Update(new Vec3(0, 0, -9), Vec3.Zero, 1 / 60f, MathF.PI * .99f, .2f, true);
        Assert.True(c.Forward.Z < -.3f, $"{c.Forward}");
        for (int i = 0; i < 600; i++) c.Update(new Vec3(0, 0, i < 300 ? 9 : 0), Vec3.Zero, 1 / 60f);
        Assert.Equal(1, c.Forward.Length, .001f); Assert.True(float.IsFinite(c.Position.Length));
    }

    [Fact]
    public void 強さごとの値が試作と同じ()
    {
        var data = JsonDocument.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "prototype-values.json"))).RootElement.GetProperty("comfort");
        for (int i = 0; i < 3; i++)
        {
            var s = ComfortSettings.For((ComfortLevel)i); var e = data[i];
            foreach (var (k, v) in new[] { ("auto", s.AutoTurn), ("ult", s.UltTurn), ("fol", s.Follow), ("dead", s.DeadZone), ("turn", s.FlyTurn), ("vg", s.Vignette), ("dust", s.Dust), ("fov", s.FovKick), ("orb", s.Orbit), ("sh", s.Shake), ("far", s.Distance) })
                Assert.True(e.GetProperty(k).GetSingle() == v, $"{(ComfortLevel)i} の {k}");
        }
    }
}
