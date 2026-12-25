using System;

namespace Replobo.Core
{
    /// <summary>1対1の、1人分の結果。</summary>
    public struct DuelResult
    {
        public int Floor;
        public float Seconds;
        public int Resonances, Parries, Dodges, PartsBroken, MaxCombo;
        public bool NoDamage;
    }

    /// <summary>RTAモードの点数。docs/spec.md の2章と同じ式。</summary>
    public static class RtaScore
    {
        public const int MaxFloor = 10;
        const long FloorUnit = 100_000_000;

        public static float TargetSeconds(int floor) => floor == 5 || floor == 10 ? 180 : 120;

        /// <summary>1人分の点数。勝った時だけ数える。</summary>
        public static int Duel(DuelResult r)
        {
            if (r.Floor < 1 || r.Floor > MaxFloor) throw new ArgumentOutOfRangeException(nameof(r), "階層は1〜10");
            double left = Math.Max(0, TargetSeconds(r.Floor) - r.Seconds);
            int s = 1000 * r.Floor
                + (int)Math.Floor(left * 100 + 1e-3)
                + 200 * Cap(r.Resonances, 15) + 150 * Cap(r.Parries, 15) + 100 * Cap(r.Dodges, 15)
                + 300 * Cap(r.PartsBroken, 5) + 20 * Cap(r.MaxCombo, 100);
            return r.NoDamage ? (int)((long)s * 13 / 10) : s;
        }

        /// <summary>レースの点数。速いほど高い。</summary>
        public static int Race(float baseSeconds, float seconds)
            => seconds > 0 ? (int)Math.Floor((double)baseSeconds / seconds * 100_000 + 1e-3) : 0;

        /// <summary>ランキングに送る1つの値。到達階層が先、同じならスコアで決まる。</summary>
        public static long Pack(int floor, long score)
        {
            if (floor < 0 || floor > MaxFloor) throw new ArgumentOutOfRangeException(nameof(floor));
            return floor * FloorUnit + Math.Clamp(score, 0, FloorUnit - 1);
        }

        public static (int floor, long score) Unpack(long value) => ((int)(value / FloorUnit), value % FloorUnit);

        static int Cap(int n, int max) => Math.Clamp(n, 0, max);
    }
}
