using System.Collections.Generic;

namespace Replobo.Core
{
    /// <summary>1コマ分の操作。スティックは、右が+X、敵の方が+Y。カメラを回した分は、渡す側で直す。</summary>
    public struct DuelInput
    {
        public float X, Y;
        /// <summary>押し続けている間ずっとtrue。</summary>
        public bool Rise, Shoot;
        /// <summary>押したコマだけtrue。</summary>
        public bool Light, Heavy, Parry, Dodge, ShootPressed, Replica, Ultimate;
    }

    public enum HeroState { Idle, Dash, Cut, Parry, ParryHit, Hurt, Dodge, Ultimate }
    public enum FoeState { Far, Tell, Rush, Attack, Beam, Stagger, Air, Pushed, Stunned, Roar, Captured }
    public enum HitSource { Hero, Replica, Gun, Deflected }

    public enum DuelEventType
    {
        Swing, FoeHit, FoeGuard, Parried, ParryTooEarly, Dodged, Resonance, FoeStunned, FoePartBroken, HeroPartBroken,
        HeroHurt, HeroEndured, BulletDeflected, HeroShot, FoeShot, FoeTell, FoeBeam, Phase2, ReplicaStart, ReplicaEnd,
        GaugeFull, UltimateStart, UltimateFinish, Win, Lose,
        /// <summary>時間を遅くする合図。Valueが秒数、Scaleが速さ。</summary>
        HitStop,
    }

    /// <summary>見た目と音の側へ伝える出来事。計算の結果には影響しない。</summary>
    public struct DuelEvent
    {
        public DuelEventType Type;
        public Vec3 Position;
        public Move Move;
        public BodyPart Part;
        public HitSource Source;
        public float Value, Scale;
    }

    public struct Projectile
    {
        public Vec3 Position, Velocity;
        public float Life, Damage;
        public HitSource Source;
    }

    /// <summary>次の相手へ持ち越すもの。</summary>
    public sealed class DuelCarry
    {
        public float Hp = 100, Gauge;
        public int Replicas = -1;
        public PartHealth Parts;
    }

    /// <summary>5秒分の動きの記録。レプリカがこれをたどる。</summary>
    sealed class MoveRecord
    {
        public struct Entry { public Vec3 Offset; public bool HasHit, Parry; public Move Hit; }
        public const int Capacity = 300;
        readonly Entry[] ring = new Entry[Capacity];
        int start;
        public int Count { get; private set; }

        public void Clear() { start = Count = 0; }
        public void Add(Entry e)
        {
            if (Count < Capacity) ring[(start + Count++) % Capacity] = e;
            else { ring[start] = e; start = (start + 1) % Capacity; }
        }
        public Entry this[int i] => ring[(start + i) % Capacity];
        public void MarkHit(Move m) { if (Count > 0) { int i = (start + Count - 1) % Capacity; ring[i].HasHit = true; ring[i].Hit = m; } }
        public void MarkParry() { if (Count > 0) ring[(start + Count - 1) % Capacity].Parry = true; }
        public void CopyFrom(MoveRecord o) { Clear(); for (int i = 0; i < o.Count; i++) Add(o[i]); }
    }

    /// <summary>斬りが当たった時などに時間を遅くする。戻り値は、進めるべきコマ数。</summary>
    public sealed class SlowClock
    {
        /// <summary>速さの設定。ゆっくり、標準、速い(試作の GS と同じ)。</summary>
        public const float Slow = .72f, Standard = .88f, Fast = 1.08f;
        public float GameSpeed = Standard;
        float hold, scale = 1, left;
        public float Scale => scale;
        /// <summary>コマとコマの間のどこにいるか(0〜1)。見た目をなめらかにするために使う。</summary>
        public float Blend => left / DuelSim.Dt;

        public void Read(List<DuelEvent> events)
        {
            foreach (var e in events) if (e.Type == DuelEventType.HitStop) { hold = e.Value; scale = e.Scale; }
        }

        public int Advance(float realSeconds)
        {
            hold -= realSeconds;
            if (hold < 0) scale += (1 - scale) * (1 - System.MathF.Exp(-16 * realSeconds));
            left += realSeconds * scale * GameSpeed;
            int n = 0;
            while (left >= DuelSim.Dt && n < 4) { left -= DuelSim.Dt; n++; }
            if (n == 4 && left > DuelSim.Dt) left = 0;
            return n;
        }
    }
}
