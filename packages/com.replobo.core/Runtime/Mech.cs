using System;

namespace Replobo.Core
{
    /// <summary>機体の型。Std=アルト、Heavy=ドルガ、Swift=ラピナ、Gunner=カノープス。</summary>
    public enum Frame { Std, Heavy, Swift, Gunner }
    public enum Sword { Long, Great, Twin, Spear }
    public enum Gun { Rapid, Shot, Beam }
    public enum Armor { Normal, Heavy, Light }
    public enum Wing { Std, Wide, Fast }
    public enum Trait { Resonance, SpareReplica, UltCharge, Insight }

    /// <summary>強化で上がる割合。0.1なら+10%。RTAモードでは、すべて0の None を使う。</summary>
    public sealed class Upgrades
    {
        public static readonly Upgrades None = new Upgrades();
        public float Head, Body, Arms, Legs, Sword, Gun, Armor, Wing;
    }

    /// <summary>組み立てた機体。必殺技と型の能力は胴で決まる。</summary>
    public sealed class MechBuild
    {
        public Frame Head, Body, Arms, Legs;
        public Sword Sword;
        public Gun Gun;
        public Armor Armor;
        public Wing Wing;
        public Trait Trait;

        public static MechBuild Pure(Frame f, Trait trait = Trait.Insight) => new MechBuild { Head = f, Body = f, Arms = f, Legs = f, Trait = trait };
    }

    /// <summary>機体の性能。試作の statOf と同じ計算。</summary>
    public sealed class MechStats
    {
        public Frame Body;
        public Gun Gun;
        public Trait Trait;
        public float Damage = 1, Speed = 1, Poise = 1, Reach, TwinHit, ThrustPower = 1;
        public float Take = 1, Move = 1, DodgeCooldown = .5f, GunPower = 1;
        public float Turn = 1, FlySpeed = 1, Boost = 1, BoostTime = 1;
        public float[] PartHp = { 18, 24, 24, 28, 22 };

        public static MechStats From(MechBuild b, Upgrades up = null)
        {
            var u = up ?? Upgrades.None;
            var s = new MechStats { Body = b.Body, Gun = b.Gun, Trait = b.Trait };
            switch (b.Sword)
            {
                case Sword.Great: s.Damage = 1.45f; s.Speed = .8f; s.Poise = 1.7f; s.Reach = .9f; break;
                case Sword.Twin: s.Damage = .9f; s.Speed = 1.2f; s.Poise = .8f; s.Reach = -.5f; s.TwinHit = .6f; break;
                case Sword.Spear: s.Damage = .95f; s.Speed = .97f; s.Poise = 1.1f; s.Reach = 3; s.ThrustPower = 1.4f; break;
            }
            switch (b.Armor)
            {
                case Armor.Heavy: s.Take = .7f; s.Move = .86f; s.DodgeCooldown = .6f; break;
                case Armor.Light: s.Take = 1.25f; s.Move = 1.2f; s.DodgeCooldown = .38f; break;
            }
            switch (b.Wing)
            {
                case Wing.Wide: s.Turn = 1.28f; s.FlySpeed = .95f; s.Boost = .9f; break;
                case Wing.Fast: s.Turn = .86f; s.FlySpeed = 1.1f; s.Boost = 1.22f; s.BoostTime = 1.6f; break;
            }
            switch (b.Head)
            {
                case Frame.Heavy: s.Take *= .95f; break;
                case Frame.Swift: s.Take *= 1.06f; s.Speed *= 1.04f; break;
                case Frame.Gunner: s.GunPower *= 1.2f; s.Damage *= .96f; break;
            }
            switch (b.Body)
            {
                case Frame.Heavy: s.Take *= .82f; s.Turn *= .86f; s.FlySpeed *= .94f; s.Boost *= .95f; break;
                case Frame.Swift: s.Take *= 1.13f; s.Turn *= 1.18f; s.FlySpeed *= 1.08f; s.Boost *= 1.08f; break;
                case Frame.Gunner: s.Turn *= .95f; break;
            }
            switch (b.Arms)
            {
                case Frame.Heavy: s.Damage *= 1.3f; s.Speed *= .92f; s.Poise *= 1.4f; break;
                case Frame.Swift: s.Damage *= .9f; s.Speed *= 1.096f; s.Poise *= .9f; break;
                case Frame.Gunner: s.Damage *= .8125f; s.Speed *= .95f; s.Poise *= .9f; s.GunPower *= 1.25f; break;
            }
            switch (b.Legs)
            {
                case Frame.Heavy: s.Take *= .924f; s.Move *= .8f; s.DodgeCooldown *= 1.2f; break;
                case Frame.Swift: s.Take *= 1.085f; s.Move *= 1.28f; s.DodgeCooldown *= .7f; break;
                case Frame.Gunner: s.Move *= .9f; s.DodgeCooldown *= 1.1f; break;
            }
            s.Damage *= (1 + u.Arms) * (1 + u.Sword);
            s.GunPower *= (1 + u.Gun) * (1 + u.Head);
            s.Take /= (1 + u.Body) * (1 + u.Armor);
            s.Move *= 1 + u.Legs * .4f;
            s.DodgeCooldown /= 1 + u.Legs * .6f;
            s.BoostTime *= 1 + u.Wing * 1.5f;
            s.Boost *= 1 + u.Wing * .2f;
            s.PartHp = new[]
            {
                18 * Tough(b.Head) * (1 + u.Head), 24 * Tough(b.Arms) * (1 + u.Arms), 24 * Tough(b.Arms) * (1 + u.Arms),
                28 * Tough(b.Legs) * (1 + u.Legs), 22 * (1 + u.Wing),
            };
            return s;
        }

        static float Tough(Frame f) => f == Frame.Heavy ? 1.4f : f == Frame.Swift ? .75f : 1;
    }
}
