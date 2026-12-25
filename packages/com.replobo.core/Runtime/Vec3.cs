using System;

namespace Replobo.Core
{
    /// <summary>位置と向き。Unityと同じ左手系で、前が+Z、右が+X、上が+Y。</summary>
    public struct Vec3
    {
        public float X, Y, Z;
        public Vec3(float x, float y, float z) { X = x; Y = y; Z = z; }

        public static readonly Vec3 Zero = new Vec3(0, 0, 0);
        public static Vec3 operator +(Vec3 a, Vec3 b) => new Vec3(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
        public static Vec3 operator -(Vec3 a, Vec3 b) => new Vec3(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
        public static Vec3 operator -(Vec3 a) => new Vec3(-a.X, -a.Y, -a.Z);
        public static Vec3 operator *(Vec3 a, float k) => new Vec3(a.X * k, a.Y * k, a.Z * k);

        public float SqrLength => X * X + Y * Y + Z * Z;
        public float Length => MathF.Sqrt(SqrLength);
        public Vec3 Normalized { get { float l = Length; return l > 1e-6f ? this * (1 / l) : Zero; } }
        public Vec3 Flat => new Vec3(X, 0, Z);
        public Vec3 WithY(float y) => new Vec3(X, y, Z);

        public static float Dot(Vec3 a, Vec3 b) => a.X * b.X + a.Y * b.Y + a.Z * b.Z;
        public static float Distance(Vec3 a, Vec3 b) => (a - b).Length;
        public static Vec3 Lerp(Vec3 a, Vec3 b, float t) => a + (b - a) * t;

        /// <summary>Y軸のまわりに回す。正の角度は、上から見て時計回り(Unityと同じ)。</summary>
        public Vec3 RotatedY(float rad)
        {
            float c = MathF.Cos(rad), s = MathF.Sin(rad);
            return new Vec3(X * c + Z * s, Y, -X * s + Z * c);
        }

        public Vec3 ClampLength(float max) { float l = Length; return l > max ? this * (max / l) : this; }

        /// <summary>線分abと点cの、いちばん近い距離。</summary>
        public static float SegmentDistance(Vec3 a, Vec3 b, Vec3 c)
        {
            Vec3 ab = b - a; float q = ab.SqrLength;
            float t = q > 0 ? Math.Clamp(Dot(c - a, ab) / q, 0, 1) : 0;
            return Distance(a + ab * t, c);
        }

        public override string ToString() => $"({X:0.00}, {Y:0.00}, {Z:0.00})";
    }
}
