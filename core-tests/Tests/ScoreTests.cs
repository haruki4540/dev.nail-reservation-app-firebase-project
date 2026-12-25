using Replobo.Core;
using Xunit;

public class ScoreTests
{
    [Fact]
    public void 仕様書の例と同じ点になる() => Assert.Equal(12285, RtaScore.Duel(new DuelResult { Floor = 1, Seconds = 60, Resonances = 3, Parries = 5, Dodges = 3, MaxCombo = 40, NoDamage = true }));

    [Fact]
    public void レースの例と同じ点になる() => Assert.Equal(120000, RtaScore.Race(90, 75));

    [Fact]
    public void 上限を超えた分は数えない()
    {
        var r = new DuelResult { Floor = 1, Seconds = 500, Resonances = 15, Parries = 15, Dodges = 15, PartsBroken = 5, MaxCombo = 100 };
        int max = RtaScore.Duel(r);
        r.Resonances = r.Parries = r.Dodges = 999; r.MaxCombo = 9999;
        Assert.Equal(max, RtaScore.Duel(r));
        Assert.Equal(1000 + 3000 + 2250 + 1500 + 1500 + 2000, max);
    }

    [Fact]
    public void 階層が高い方が必ず上になる()
    {
        Assert.True(RtaScore.Pack(3, 0) > RtaScore.Pack(2, 99_999_999_999));
        Assert.True(RtaScore.Pack(3, 10) > RtaScore.Pack(3, 9));
        Assert.Equal((10, 123456L), RtaScore.Unpack(RtaScore.Pack(10, 123456)));
    }
}
