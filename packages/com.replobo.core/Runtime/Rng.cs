namespace Replobo.Core
{
    /// <summary>種が同じなら必ず同じ並びになる乱数。再現と不正チェックのために使う。</summary>
    public sealed class Rng
    {
        uint s;
        public Rng(int seed) { s = (uint)seed * 2654435769u ^ 0x9E3779B9u; if (s == 0) s = 1; for (int i = 0; i < 4; i++) NextUInt(); }
        uint NextUInt() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
        /// <summary>0以上1未満。</summary>
        public float Value() => (NextUInt() >> 8) * (1f / 16777216f);
        public float Range(float a, float b) => a + (b - a) * Value();
        public int Index(int count) => (int)(Value() * count);
        public bool Chance(float p) => Value() < p;
        /// <summary>1辺が2kの立方体の中の、ばらつき。</summary>
        public Vec3 Spread(float k) => new Vec3(Range(-k, k), Range(-k, k), Range(-k, k));
    }
}
