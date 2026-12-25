using System;

namespace Replobo.Core
{
    // ダメージ、崩し値、パリィ、部位破壊
    public sealed partial class DuelSim
    {
        public float FoeHp { get; private set; }
        public float FoeMaxHp { get; }
        public PartHealth FoeParts { get; }
        /// <summary>崩し値。100で体勢崩し。</summary>
        public float Poise { get; private set; }
        public bool Phase2 { get; private set; }

        /// <summary>パリィを受け付ける秒数。</summary>
        public float ParryWindow => (Stats.Trait == Trait.Insight ? .34f : .24f) + (FoeParts.IsBroken(BodyPart.Head) ? .1f : 0) - (HeroParts.IsBroken(BodyPart.Head) ? .05f : 0);

        /// <summary>腕が壊れた敵は、攻撃が弱くなる。</summary>
        float FoeArmPower => !FoeParts.IsBroken(BodyPart.RightArm) ? 1 : FoeParts.IsBroken(BodyPart.LeftArm) ? .5f : .7f;

        /// <summary>斬りの、いまの状況でのダメージ。</summary>
        public float SlashDamage(Move m, HitSource who, float power = 1)
        {
            float d = Moves.Get(m).Damage * Stats.Damage * power;
            if (m == Move.Slash3 || m == Move.Thrust) d *= Stats.ThrustPower;
            if (m == Move.PointBlank && Stats.Gun != Gun.Rapid) d *= 1.35f;
            if (who == HitSource.Replica) d *= .55f;
            if (who == HitSource.Hero && InsightTime > 0) d *= 1.5f;
            return d * StateBonus;
        }

        float StateBonus => FoeMode == FoeState.Stunned ? 1.8f : FoeMode == FoeState.Air ? 1.2f : 1;

        void HitFoe(Move m, HitSource who, float power)
        {
            var mv = Moves.Get(m);
            if (who == HitSource.Hero && !mv.IsHeavy && FoeMode == FoeState.Far && rng.Chance(Phase2 ? .34f : .26f))
            {
                attackWait = MathF.Min(attackWait, .3f);
                Chain(); HitStop(.05f, .05f); Emit(DuelEventType.FoeGuard, ClashPoint, 0, m);
                return;
            }
            float d = SlashDamage(m, who, power);
            FoeHp -= d;
            Chain();
            AddGauge(who == HitSource.Hero ? mv.Damage * .1f : .6f);
            if (++gain >= (Stats.Trait == Trait.SpareReplica ? 7 : 9)) { gain = 0; AddReplica(); }
            HitStop(mv.IsHeavy ? .12f : .06f, .03f);
            Emit(DuelEventType.FoeHit, FoeMid(1.3f), d, m, default, who);
            if (who == HitSource.Hero) lastOwnHit = Time; else lastReplicaHit = Time;
            if (MathF.Abs(lastOwnHit - lastReplicaHit) < (Stats.Trait == Trait.Resonance ? .55f : .35f) && Time - lastResonance > 1)
            {
                lastResonance = Time; Resonances++;
                Chain(); AddGauge(4);
                FoeHp -= Stats.Trait == Trait.Resonance ? 44 : 22;
                Emit(DuelEventType.Resonance, FoeMid(1.3f));
            }
            if (AfterFoeDamage(d, m)) return;
            if (FoeMode == FoeState.Captured || foeTime < 0) return;

            bool stunned = FoeMode == FoeState.Stunned;
            if (!stunned)
            {
                Poise += mv.Poise * Stats.Poise * power * (who == HitSource.Replica ? .5f : 1);
                if (Poise >= 100) { StunFoe(); return; }
                bool open = FoeMode == FoeState.Far || FoeMode == FoeState.Stagger || FoeMode == FoeState.Air || FoeMode == FoeState.Pushed || FoeMode == FoeState.Beam && mv.IsHeavy;
                if (!open) return;
                bool push = mv.Effect == HitEffect.Push || mv.Effect == HitEffect.Slam;
                bool air = mv.Effect == HitEffect.Launch || FoeMode == FoeState.Air && !push;
                if (!air) staggerCount++;
                SetFoe(air ? FoeState.Air : push ? FoeState.Pushed : FoeState.Stagger);
            }
            switch (mv.Effect)
            {
                case HitEffect.Launch: foeVelocity = new Vec3(0, 24, 0); break;
                case HitEffect.Slam: foeVelocity = (Away * -10).WithY(-38); break;
                case HitEffect.Pierce: foeVelocity = Away * -16; break;
                case HitEffect.Push: foeVelocity = Away * -30; break;
                default: foeVelocity = (Away * -3).WithY(FoeMode == FoeState.Air ? 2.5f : 0); break;
            }
        }

        void ShotHitsFoe(Projectile s)
        {
            float d = s.Damage * StateBonus * (s.Source == HitSource.Gun ? Stats.GunPower : 1);
            FoeHp -= d;
            Emit(DuelEventType.FoeHit, s.Position, d, default, default, s.Source);
            AfterFoeDamage(d, null, s.Source != HitSource.Deflected);
        }

        /// <summary>部位、撃破、後半への切り替えを調べる。ここで処理が終わるならtrue。</summary>
        bool AfterFoeDamage(float d, Move? m, bool parts = true)
        {
            if (FoeHp > 0 && parts) DamageFoePart(d, m);
            if (FoeHp <= 0) { WinDuel(); return true; }
            if (Phase2 || FoeHp >= FoeMaxHp * .5f || State == HeroState.Ultimate) return false;
            Phase2 = true;
            SetFoe(FoeState.Roar);
            Emit(DuelEventType.Phase2, FoeMid());
            return true;
        }

        bool HurtFoe(float d) { FoeHp -= d; if (FoeHp > 0) return false; WinDuel(); return true; }

        void WinDuel() { FoeHp = 0; Won = true; foeShots.Clear(); HitStop(.5f, .12f); Emit(DuelEventType.Win, FoeMid()); }

        void StunFoe()
        {
            Poise = 0;
            SetFoe(FoeState.Stunned);
            HitStop(.3f, .08f); Emit(DuelEventType.FoeStunned, FoeMid());
        }

        void DamageFoePart(float d, Move? m)
        {
            if (FoeParts.BrokenCount == PartHealth.Count) return;
            var p = m.HasValue ? Moves.Get(m.Value).Aim : rng.Chance(.5f) ? BodyPart.LeftArm : BodyPart.Wings;
            if (State == HeroState.Ultimate || FoeParts.IsBroken(p) && rng.Chance(.5f))
            {
                int skip = rng.Index(PartHealth.Count - FoeParts.BrokenCount);
                for (int i = 0; i < PartHealth.Count; i++) if (!FoeParts.IsBroken((BodyPart)i) && skip-- == 0) { p = (BodyPart)i; break; }
            }
            if (!FoeParts.Damage(p, d)) return;
            PartsBroken++;
            // 残りの弾を消さないと、撃ち終わるのを待ったまま攻撃しなくなる
            if (p == BodyPart.LeftArm) shotsLeft = 0;
            AddGauge(14); HitStop(.22f, .08f);
            Emit(DuelEventType.FoePartBroken, FoeMid(), 0, default, p);
            if (FoeMode == FoeState.Captured || FoeMode == FoeState.Stunned || FoeMode == FoeState.Roar) return;
            shotsLeft = 0;
            SetFoe(FoeState.Pushed); foeTime = -.7f;
            foeVelocity = Away * -22;
        }

        /// <summary>パリィ成功。体勢を崩したらtrue。</summary>
        bool ParrySuccess(bool own)
        {
            Parries++; Chain(); AddGauge(8); Poise += 26;
            HitStop(.13f, .03f); Emit(DuelEventType.Parried, ClashPoint, 0, default, default, own ? HitSource.Hero : HitSource.Replica);
            if (Parries % 2 == 0) AddReplica();
            if (own) Enter(HeroState.ParryHit);
            if (Poise < 100) return false;
            StunFoe(); return true;
        }

        static readonly BodyPart[] heroHitTable =
        {
            BodyPart.LeftArm, BodyPart.RightArm, BodyPart.LeftArm, BodyPart.RightArm, BodyPart.Head, BodyPart.Legs, BodyPart.Legs, BodyPart.Wings,
        };

        void HurtHero(float d, bool heavy)
        {
            d *= Stats.Take * Foe.DamageScale;
            Hp -= d; TookDamage = true; ComboCount = 0;
            Emit(DuelEventType.HeroHurt, HeroMid(1.3f), d);
            if (Hp <= 0) { Hp = 0; Lost = true; HitStop(.8f, .2f); Emit(DuelEventType.Lose, HeroMid()); return; }
            DamageHeroPart(d * 1.15f);
            AddGauge(d * .4f);
            if (!heavy) Invulnerable = .12f;
            else if (Stats.Body == Frame.Heavy && State == HeroState.Cut) { Invulnerable = .35f; HitStop(.05f, .08f); Emit(DuelEventType.HeroEndured, HeroMid()); }
            else { Invulnerable = .6f; Enter(HeroState.Hurt); HitStop(.07f, .05f); }
        }

        void DamageHeroPart(float d)
        {
            int n = 0;
            foreach (var p in heroHitTable) if (!HeroParts.IsBroken(p)) n++;
            if (n == 0) return;
            int skip = rng.Index(n);
            foreach (var p in heroHitTable)
            {
                if (HeroParts.IsBroken(p) || skip-- != 0) continue;
                if (HeroParts.Damage(p, d)) { WeakenHero(p); Emit(DuelEventType.HeroPartBroken, HeroMid(), 0, default, p); }
                return;
            }
        }

        void WeakenHero(BodyPart p)
        {
            bool arms = HeroParts.IsBroken(BodyPart.LeftArm) && HeroParts.IsBroken(BodyPart.RightArm);
            switch (p)
            {
                case BodyPart.LeftArm: if (arms) Stats.Damage *= .62f; break;
                case BodyPart.RightArm: Stats.Damage *= arms ? .78f * .62f : .78f; break;
                case BodyPart.Legs: Stats.Move *= .75f; Stats.DodgeCooldown *= 1.4f; break;
                case BodyPart.Wings: Stats.Turn *= .85f; Stats.Boost *= .78f; break;
            }
        }
    }
}
