using Replobo.Core;
using Xunit;
using Xunit.Abstractions;

/// <summary>自動操縦で何度も戦わせ、機体ごとの強さがかたよっていないかを見る。</summary>
public class BalanceTests
{
    readonly ITestOutputHelper log;
    public BalanceTests(ITestOutputHelper log) => this.log = log;
    const int Runs = 200;

    float Median(string name, MechBuild b)
    {
        var all = Enumerable.Range(1, Runs).AsParallel().Select(i => Bot.Play(b, i)).ToArray();
        var t = all.Select(s => s.Time).OrderBy(x => x).ToArray();
        log.WriteLine($"{name}: 中央値 {t[Runs / 2]:0.0}秒({t[Runs / 20]:0.0}〜{t[Runs * 19 / 20]:0.0}) 勝率 {all.Average(s => s.Won ? 1 : 0):P0} 残りHP {all.Average(s => s.Hp):0} 部位 {all.Average(s => s.PartsBroken):0.0} パリィ {all.Average(s => s.Parries):0.0} 共鳴 {all.Average(s => s.Resonances):0.0} コンボ {all.Average(s => s.MaxCombo):0} 点 {all.Average(s => RtaScore.Duel(s.Result())):0}");
        Assert.All(all, s => Assert.True(s.Finished && !float.IsNaN(s.HeroPos.Length) && !float.IsNaN(s.FoePos.Length)));
        return t[Runs / 2];
    }

    [Theory]
    [InlineData(Frame.Std)] [InlineData(Frame.Heavy)] [InlineData(Frame.Swift)] [InlineData(Frame.Gunner)]
    public void 機体の型(Frame f) => Assert.InRange(Median(f.ToString(), MechBuild.Pure(f)), 25, 55);

    [Theory]
    [InlineData(Sword.Great)] [InlineData(Sword.Twin)] [InlineData(Sword.Spear)]
    public void 剣(Sword w) { var b = MechBuild.Pure(Frame.Std); b.Sword = w; Assert.InRange(Median(w.ToString(), b), 25, 55); }

    /// <summary>
    /// 試作にあった不具合の見張り。敵の左腕が連射の途中で壊れると敵が攻撃しなくなり、
    /// 戦域の端では自機の斬り込みが届かず、戦いが終わらなくなっていた。
    /// </summary>
    [Fact]
    public void どの型と剣でも戦いが必ず終わる()
    {
        var bad = from f in Enum.GetValues<Frame>() from w in Enum.GetValues<Sword>() from seed in Enumerable.Range(1, 200) select (f, w, seed);
        var stuck = bad.AsParallel().Where(x => { var b = MechBuild.Pure(x.f); b.Sword = x.w; return !Bot.Play(b, x.seed).Finished; }).ToArray();
        Assert.True(stuck.Length == 0, "終わらない戦い: " + string.Join(" ", stuck.Take(5)));
    }
}
