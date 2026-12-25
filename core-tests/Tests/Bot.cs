using Replobo.Core;

/// <summary>自動操縦。prototype/test/run.js の一騎打ちと同じ考え方で操作する。</summary>
sealed class Bot
{
    static readonly int[] order = { 0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 4 };
    int n = -1, k = -1;

    public DuelInput Next(DuelSim s)
    {
        var i = new DuelInput(); n++;
        if (s.TimeToImpact >= 0)
        {
            if (s.CurrentFoeAttack == FoeAttack.Red) i.Dodge = s.TimeToImpact < .2f; else i.Parry = s.TimeToImpact < .09f;
        }
        else if (s.FoeMode == FoeState.Beam) { i.X = 1; i.Dodge = n % 30 == 0; }
        else if (s.FoeMode != FoeState.Tell && s.FoeMode != FoeState.Rush && s.FoeMode != FoeState.Roar && n % 13 == 0)
        {
            k = (k + 1) % order.Length;
            i.Light = order[k] == 0; i.Heavy = order[k] == 1; i.ShootPressed = order[k] == 4;
        }
        i.Replica = n % 260 == 200;
        i.Ultimate = s.Gauge >= 100;
        return i;
    }

    /// <summary>
    /// 画面と同じ進み方で1戦する。斬った時のスローの間も、ボタンは実際の時間で押す。
    /// 進まなかったコマの操作は、次に進むコマへ渡す。
    /// </summary>
    public static DuelSim Play(MechBuild build, int seed, float maxSeconds = 200, Action<DuelSim> each = null)
    {
        var sim = new DuelSim(build, FoeSpec.Valg(), seed); var bot = new Bot(); var clock = new SlowClock(); DuelInput held = default;
        while (!sim.Finished && sim.Time < maxSeconds)
        {
            var i = bot.Next(sim);
            if (i.Light || i.Heavy || i.ShootPressed) { held.Light = i.Light; held.Heavy = i.Heavy; held.ShootPressed = i.ShootPressed; }
            held.X = i.X; held.Parry |= i.Parry; held.Dodge |= i.Dodge; held.Replica |= i.Replica; held.Ultimate |= i.Ultimate;
            for (int n = clock.Advance(DuelSim.Dt); n > 0 && !sim.Finished; n--) { sim.Step(held); held = default; clock.Read(sim.Events); each?.Invoke(sim); }
        }
        return sim;
    }
}
