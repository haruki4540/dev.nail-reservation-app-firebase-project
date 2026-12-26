using System;

namespace Replobo.Core
{
    public enum ComfortLevel { Off, Low, High }

    /// <summary>酔い対策の値。試作(stage1.html)の CMF と同じ。根拠は docs/comfort.md。角度はラジアン。</summary>
    public sealed class ComfortSettings
    {
        /// <summary>カメラが自動で回る速さの上限(毎秒)。UltTurn は必殺技中。</summary>
        public float AutoTurn, UltTurn;
        /// <summary>自機と敵の向きに付いていく速さの上限(毎秒)。</summary>
        public float Follow;
        /// <summary>上下に動いてもカメラがほとんど動かない幅。</summary>
        public float DeadZone;
        /// <summary>飛行の旋回の倍率。</summary>
        public float FlyTurn;
        /// <summary>回っている時に画面の端を暗くする強さ(0〜1)。</summary>
        public float Vignette;
        /// <summary>流れる塵、加速で広がる画角、演出での回り込み、画面の揺れの倍率。</summary>
        public float Dust, FovKick, Orbit, Shake;
        /// <summary>カメラの距離の倍率。</summary>
        public float Distance;
        /// <summary>画面に固定した枠と水平線の濃さ。0は出さない。</summary>
        public float RestFrame;

        public static ComfortSettings For(ComfortLevel level)
        {
            switch (level)
            {
                case ComfortLevel.Off: return new ComfortSettings { AutoTurn = .95f, UltTurn = 1.2f, Follow = .8f, DeadZone = 0, FlyTurn = 1, Vignette = 0, Dust = 1, FovKick = 1, Orbit = 1, Shake = 1, Distance = 1, RestFrame = 0 };
                case ComfortLevel.High: return new ComfortSettings { AutoTurn = .6f, UltTurn = .6f, Follow = .5f, DeadZone = 3.4f, FlyTurn = .8f, Vignette = .6f, Dust = .25f, FovKick = 0, Orbit = 0, Shake = 0, Distance = 1.12f, RestFrame = .65f };
                default: return new ComfortSettings { AutoTurn = .95f, UltTurn = .9f, Follow = .8f, DeadZone = 2.2f, FlyTurn = 1, Vignette = .4f, Dust = .7f, FovKick = .5f, Orbit = .6f, Shake = 1, Distance = 1, RestFrame = .36f };
            }
        }
    }

    /// <summary>カメラを酔いにくく動かすための計算。アプリのカメラの作りが違っても、1つずつ使える。</summary>
    public static class Comfort
    {
        /// <summary>コマ数によらず同じ割合だけ近づける。</summary>
        public static float Ease(float rate, float dt) => 1 - MathF.Exp(-rate * dt);

        /// <summary>高さの遊び。幅の中ではゆっくり、超えた分だけ素早く付いていく。</summary>
        public static float CalmHeight(float current, float target, float deadZone, float dt)
        {
            float d = target - current, a = MathF.Abs(d);
            if (deadZone <= 0) return target;
            return current + MathF.Sign(d) * (MathF.Max(0, a - deadZone) * Ease(9, dt) + MathF.Min(a, deadZone) * Ease(.3f, dt));
        }

        /// <summary>行き過ぎないばね。急に動き出さず、コマ数が変わっても同じ動きになる。</summary>
        public static void Spring(ref Vec3 x, ref Vec3 v, Vec3 to, float w, float dt)
        {
            float e = MathF.Exp(-w * dt);
            Vec3 d = x - to, k = (v + d * w) * dt;
            x = to + (d + k) * e;
            v = (v - k * w) * e;
        }

        /// <summary>向きを、最大 maxAngle だけ目標へ近づける。どちらも長さ1。</summary>
        public static Vec3 TurnTowards(Vec3 from, Vec3 to, float maxAngle)
        {
            float a = Angle(from, to);
            if (a <= maxAngle || a < 1e-5f) return to;
            Vec3 side = (to - from * Vec3.Dot(from, to)).Normalized;
            if (side.SqrLength < .5f) side = new Vec3(from.Z, 0, -from.X).Normalized;
            return (from * MathF.Cos(maxAngle) + side * MathF.Sin(maxAngle)).Normalized;
        }

        public static float Angle(Vec3 a, Vec3 b) => 2 * MathF.Atan2((a - b).Length, (a + b).Length);

        /// <summary>画面の端の暗さの目標。毎秒0.3ラジアンから暗くし、1.3で一番暗くなる。</summary>
        public static float VignetteTarget(float turnPerSecond, ComfortSettings s) => Math.Clamp(turnPerSecond - .3f, 0, 1) * s.Vignette;
    }

    /// <summary>
    /// 一騎打ちのカメラ。Unityでは Position を transform.position に、Forward を Quaternion.LookRotation(Forward, Vector3.up) に渡す。
    /// 上は常に世界の上なので、画面は横に傾かない。計算の1/60秒ではなく、描画の毎コマに実時間で呼ぶ(斬った時の時間停止の間も止めない)。
    /// </summary>
    public sealed class DuelCamera
    {
        public ComfortSettings Settings = ComfortSettings.For(ComfortLevel.Low);
        /// <summary>プレイヤーが選ぶカメラの距離。標準1、遠い1.18。</summary>
        public float UserDistance = 1;
        public Vec3 Position { get; private set; }
        public Vec3 Forward { get; private set; }
        public float Vignette { get; private set; }

        Vec3 look, posV, lookV, back;
        float near, heroY, midY; bool ready;

        /// <summary>戦いの始まりなど、画面が切り替わる時に呼ぶ。次の Update は、その場に置く。</summary>
        public void Cut() => ready = false;

        /// <param name="lookYaw">指で見回した角度。正で、カメラが上から見て時計回りに回り込む。</param>
        /// <param name="lookPitch">指で見回した上下の角度。正で、カメラが下がって見上げる。</param>
        /// <param name="looking">指で見回している間はtrue。自動の上限をかけない。</param>
        /// <param name="ultimate">必殺技中の上限を使う。演出用の構図はアプリの側で作る。</param>
        public void Update(Vec3 hero, Vec3 foe, float dt, float lookYaw = 0, float lookPitch = 0, bool looking = false, bool ultimate = false)
        {
            if (dt <= 0) return;
            var s = Settings;
            Vec3 want = (hero - foe).Flat.Normalized;
            if (want.SqrLength < .5f) want = ready ? back : new Vec3(0, 0, -1);
            float close = 1 - Math.Clamp((MathF.Min(20, Vec3.Distance(hero, foe)) - 5) / 12, 0, 1);
            if (!ready) { back = want; near = close; heroY = hero.Y; midY = (hero.Y + foe.Y) / 2; }

            near += (close - near) * Comfort.Ease(.7f, dt);
            float a = Comfort.Angle(back, want);
            back = Comfort.TurnTowards(back, want, MathF.Min(a * Comfort.Ease(2.2f, dt), s.Follow * dt)).Flat.Normalized;
            heroY = Comfort.CalmHeight(heroY, hero.Y, s.DeadZone, dt);
            midY = Comfort.CalmHeight(midY, Lerp(hero.Y, foe.Y, Lerp(.5f, .52f, near)), s.DeadZone, dt);

            float r = Lerp(10.5f, 8.6f, near) * s.Distance * UserDistance, side = Lerp(2.6f, 8.4f, near), h = Lerp(2.9f, 2.4f, near);
            Vec3 pos = (hero + back * r + new Vec3(-back.Z, 0, back.X) * side).WithY(heroY + h);
            Vec3 aim = Vec3.Lerp(hero, foe, Lerp(.5f, .52f, near)).WithY(midY + .8f);
            float w = 7.5f;
            if (MathF.Abs(lookYaw) + MathF.Abs(lookPitch) > .002f)
            {
                Vec3 o = (pos - aim).RotatedY(lookYaw); float len = o.Length;
                float pitch = Math.Clamp(MathF.Asin(Math.Clamp(o.Y / len, -1, 1)) - lookPitch, -.7f, 1.35f);
                pos = aim + (o.Flat.Normalized * MathF.Cos(pitch)).WithY(MathF.Sin(pitch)) * len;
                w = looking ? 20 : 8.75f;
            }

            if (!ready)
            {
                Position = pos; look = aim; posV = lookV = Vec3.Zero; Forward = (aim - pos).Normalized; Vignette = 0; ready = true;
                return;
            }
            Vec3 p = Position;
            Comfort.Spring(ref p, ref posV, pos, w, dt);
            Comfort.Spring(ref look, ref lookV, aim, 7.5f, dt);
            Position = p;
            Vec3 before = Forward, to = (look - p).Normalized;
            Forward = looking ? to : Comfort.TurnTowards(before, to, (ultimate ? s.UltTurn : s.AutoTurn) * dt);
            Vignette += (Comfort.VignetteTarget(Comfort.Angle(before, Forward) / dt, s) - Vignette) * Comfort.Ease(4, dt);
        }

        static float Lerp(float a, float b, float t) => a + (b - a) * t;
    }
}
