using System;

namespace Replobo.Core
{
    /// <summary>壊れる部位。胴は本体のHPそのものなので、ここには入れない。</summary>
    public enum BodyPart { Head, LeftArm, RightArm, Legs, Wings }

    /// <summary>1機分の、部位ごとの体力。</summary>
    public sealed class PartHealth
    {
        public const int Count = 5;
        readonly float[] max = new float[Count], hp = new float[Count];
        readonly bool[] broken = new bool[Count];

        /// <param name="values">頭、左腕、右腕、脚、翼の順。</param>
        public PartHealth(float[] values, float scale = 1)
        {
            if (values.Length != Count) throw new ArgumentException("部位の数が合わない", nameof(values));
            for (int i = 0; i < Count; i++) hp[i] = max[i] = values[i] * scale;
        }

        public float Max(BodyPart p) => max[(int)p];
        public float Hp(BodyPart p) => hp[(int)p];
        public bool IsBroken(BodyPart p) => broken[(int)p];
        public int BrokenCount { get { int n = 0; foreach (var b in broken) if (b) n++; return n; } }

        /// <summary>壊れた瞬間だけtrueを返す。</summary>
        public bool Damage(BodyPart p, float d)
        {
            int i = (int)p;
            if (broken[i]) return false;
            hp[i] -= d;
            if (hp[i] > 0) return false;
            hp[i] = 0; broken[i] = true; return true;
        }

        /// <summary>最大値の何割かまで直す。すでにそれより多ければ変えない。</summary>
        public void Repair(BodyPart p, float ratio)
        {
            int i = (int)p;
            if (ratio <= 0) return;
            hp[i] = MathF.Max(hp[i], max[i] * MathF.Min(1, ratio)); broken[i] = false;
        }
    }
}
