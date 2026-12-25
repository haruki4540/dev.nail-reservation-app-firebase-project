using System.Text.Json;
using Replobo.Core;
using Xunit;

/// <summary>試作(prototype/stage1.html)から書き出した値と、C#の値が同じかを確かめる。</summary>
public class PrototypeParityTests
{
    static readonly JsonElement data = JsonDocument.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "prototype-values.json"))).RootElement;
    static readonly string[] frames = { "std", "heavy", "swift", "gunner" }, parts = { "hh", "aL", "aR", "lg", "wn" };
    static readonly string[] moveKeys = { "s1", "s2", "x3", "s3", "hvy", "slam", "up", "spn", "thr", "gn" }, effects = { "", "push", "slam", "air", "thr" };

    static float F(JsonElement e, string k) => e.GetProperty(k).GetSingle();
    static int At(string[] a, JsonElement e, string k) { int i = Array.IndexOf(a, e.GetProperty(k).ToString()); Assert.True(i >= 0, k); return i; }

    [Fact]
    public void 技の値が同じ()
    {
        Assert.Equal(moveKeys.Length, data.GetProperty("moves").EnumerateObject().Count());
        for (int i = 0; i < moveKeys.Length; i++)
        {
            var want = data.GetProperty("moves").GetProperty(moveKeys[i]); var got = Moves.Get((Move)i);
            Assert.Equal(F(want, "damage"), got.Damage);
            Assert.Equal(F(want, "poise"), got.Poise);
            Assert.Equal(F(want, "length"), got.Length);
            Assert.Equal(want.GetProperty("heavy").GetBoolean(), got.IsHeavy);
            Assert.Equal(At(effects, want, "effect"), (int)got.Effect);
            Assert.Equal(At(parts, want, "aim"), (int)got.Aim);
            Assert.Equal(want.GetProperty("hits").EnumerateArray().Select(x => x.GetSingle()), got.Hits);
        }
    }

    [Fact]
    public void 部品を混ぜた機体の性能が同じ()
    {
        int n = 0;
        foreach (var e in data.GetProperty("stats").EnumerateArray())
        {
            var b = e.GetProperty("build");
            var s = MechStats.From(new MechBuild
            {
                Head = (Frame)At(frames, b, "hh"), Body = (Frame)At(frames, b, "bd"), Arms = (Frame)At(frames, b, "am"), Legs = (Frame)At(frames, b, "lg"),
                Sword = (Sword)At(new[] { "std", "great", "twin", "spear" }, b, "sw"), Armor = (Armor)At(new[] { "0", "1", "-1" }, b, "ar"),
                Wing = (Wing)At(new[] { "std", "wide", "fast" }, b, "wn"), Gun = (Gun)At(new[] { "rapid", "shot", "beam" }, b, "gn"),
            });
            void Same(string k, float got) => Assert.True(MathF.Abs(F(e, k) - got) < 1e-4f, $"{b} の {k}: 試作 {F(e, k)}、C# {got}");
            Same("dmg", s.Damage); Same("sp", s.Speed); Same("po", s.Poise); Same("rc", s.Reach); Same("tw", s.TwinHit); Same("th", s.ThrustPower);
            Same("take", s.Take); Same("mv", s.Move); Same("dg", s.DodgeCooldown); Same("gx", s.GunPower);
            Same("turn", s.Turn); Same("fly", s.FlySpeed); Same("bst", s.Boost); Same("bo", s.BoostTime);
            n++;
        }
        Assert.Equal(256 + 36, n);
    }

    [Fact]
    public void 敵の値が同じ()
    {
        var foe = FoeSpec.Valg(); var keys = new[] { "e1", "e2", "et" };
        Assert.Equal(data.GetProperty("foeParts").EnumerateArray().Select(x => x.GetSingle()), foe.PartHp);
        Assert.Equal(data.GetProperty("foeAttacks").EnumerateArray().Select(x => x.GetSingle()), Enumerable.Range(0, 3).Select(i => FoeAttackData.Get((FoeAttack)i).Hit));
        string Text(FoeAttack[][] p) => string.Join("/", p.Select(a => string.Join(",", a.Select(x => keys[(int)x]))));
        string Want(string k) => string.Join("/", data.GetProperty(k).EnumerateArray().Select(a => string.Join(",", a.EnumerateArray().Select(x => x.GetString()))));
        Assert.Equal(Want("patterns"), Text(foe.Patterns));
        Assert.Equal(Want("patterns2"), Text(foe.Patterns2));
    }

    [Fact]
    public void 必殺技の時間割が同じ()
    {
        for (int i = 0; i < 4; i++)
        {
            var want = data.GetProperty("ults").GetProperty(frames[i]); var got = Ultimate.Get((Frame)i);
            Assert.Equal(want.GetProperty("name").GetString(), got.Name);
            Assert.Equal(F(want, "end"), got.End);
            Assert.Equal(F(want, "finishAt"), got.FinishAt);
            Assert.Equal(F(want, "damage"), got.FinishDamage);
            var cuts = want.GetProperty("cuts").EnumerateArray().Select(x => x.GetSingle()).ToArray();
            Assert.Equal(cuts.Length, got.Cuts.Length);
            for (int c = 0; c < cuts.Length; c++) Assert.Equal(cuts[c], got.Cuts[c].At, .0001f);
        }
    }
}
