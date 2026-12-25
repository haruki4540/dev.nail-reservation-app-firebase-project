using System;

namespace Replobo.Core
{
    // 敵の動き
    public sealed partial class DuelSim
    {
        public Vec3 FoePos { get; private set; }
        public FoeState FoeMode { get; private set; }
        public FoeAttack CurrentFoeAttack { get; private set; }
        /// <summary>攻撃が当たるまでの秒数。攻撃中でなければ負。</summary>
        public float TimeToImpact => FoeMode == FoeState.Attack && !foeStruck ? MathF.Max(0, (foeAttack.Hit - foeAttackTime) / foeAttackSpeed) : -1;
        public bool BeamFiring => FoeMode == FoeState.Beam && beamLeft <= .65f && beamLeft > .1f;
        public Vec3 BeamFrom { get; private set; }
        public Vec3 BeamTarget { get; private set; }

        float foeTime, foeAttackTime, foeAttackSpeed = 1, attackWait = 2.2f, shotWait = 2, strafeWait, beamLeft;
        int shotsLeft, staggerCount, patternIndex;
        bool foeStruck, seenRed, beamHit;
        FoeAttack[] pattern;
        FoeAttackData foeAttack;
        Vec3 foeVelocity, farTarget;

        static readonly FoeAttack[] firstLesson = { FoeAttack.Slash1 }, redLesson = { FoeAttack.Red };

        void SetFoe(FoeState s) { FoeMode = s; foeTime = 0; }
        void ToFar(float wait) { SetFoe(FoeState.Far); strafeWait = 0; attackWait = wait; }
        void Drift(float k) { foeVelocity = foeVelocity * MathF.Exp(-k * Dt); FoePos += foeVelocity * Dt; }
        void Go(Vec3 to, float k) { foeVelocity = (to - FoePos) * k; FoePos += foeVelocity * Dt; }

        void StepFoe()
        {
            foeTime += Dt;
            switch (FoeMode)
            {
                case FoeState.Captured: break;
                case FoeState.Roar:
                    Go((HeroPos - Away * 16).WithY(HeroPos.Y + 1), 2.5f);
                    if (foeTime > 1.5f) ToFar(.5f);
                    break;
                case FoeState.Stunned: Drift(3); if (foeTime > 3) ToFar(1.2f); break;
                case FoeState.Pushed: Drift(3); if (foeTime > .6f) ToFar(MathF.Min(attackWait, .6f)); break;
                case FoeState.Stagger:
                case FoeState.Air:
                    bool air = FoeMode == FoeState.Air;
                    Drift(air ? 5 : 4);
                    if (foeTime > (air ? .95f : .5f)) ToFar(MathF.Min(attackWait, .45f));
                    else if (staggerCount > (Phase2 ? 5 : 7) && foeTime > .14f)
                    {
                        // 斬られ続けたら、離れて反撃する
                        staggerCount = 0; SetFoe(FoeState.Pushed); foeTime = .2f; attackWait = .12f; foeVelocity = Away * -46;
                    }
                    break;
                case FoeState.Far: StepFar(); break;
                case FoeState.Beam: StepBeam(); break;
                case FoeState.Tell: Drift(3); if (foeTime > (FoeParts.IsBroken(BodyPart.Wings) ? .55f : .34f)) SetFoe(FoeState.Rush); break;
                case FoeState.Rush:
                {
                    var to = HeroPos - Away * 5 - FoePos; float l = to.Length;
                    foeVelocity = to.Normalized * MathF.Min(FoeParts.IsBroken(BodyPart.Legs) ? 46 : 78, l / Dt);
                    FoePos += foeVelocity * Dt;
                    if (l < 1.2f || foeTime > 1.1f) Strike();
                    break;
                }
                case FoeState.Attack: StepAttack(); break;
            }
        }

        Vec3 FoeMuzzle => FoeMid(1.3f) + Away * 1.6f;

        void StepFar()
        {
            if ((strafeWait -= Dt) < 0)
            {
                strafeWait = rng.Range(.9f, 1.8f);
                farTarget = HeroPos + Away.RotatedY(rng.Range(-.75f, .75f)) * -rng.Range(13, 18) + new Vec3(0, rng.Range(-3, 4), 0);
            }
            Go(farTarget, FoeParts.IsBroken(BodyPart.Wings) ? .8f : 1.7f);
            attackWait -= Dt; shotWait -= Dt;
            bool armed = !FoeParts.IsBroken(BodyPart.LeftArm);
            if (shotWait < 0 && foeTime > .3f && armed)
            {
                if (shotsLeft <= 0) shotsLeft = Phase2 ? 4 : 3;
                shotWait = --shotsLeft > 0 ? .17f : rng.Range(1.5f, 2.4f);
                var p = FoeMuzzle;
                var aim = HeroMid() + new Vec3(rng.Range(-.8f, .8f), rng.Range(-.6f, .6f), 0) - p;
                foeShots.Add(new Projectile { Position = p, Velocity = aim.Normalized * (Phase2 ? 36 : 30), Life = 3, Damage = 3 });
                Emit(DuelEventType.FoeShot, p);
            }
            if (attackWait >= 0 || shotsLeft > 0) return;
            if (Parries > 1 && seenRed && armed && rng.Chance(Phase2 ? .3f : .2f))
            {
                SetFoe(FoeState.Beam); beamLeft = 1.75f; beamHit = false; BeamTarget = HeroMid(); BeamFrom = FoeMuzzle;
                Emit(DuelEventType.FoeBeam, BeamFrom);
                return;
            }
            var list = Phase2 ? Foe.Patterns2 : Foe.Patterns;
            pattern = list[rng.Index(list.Length)];
            // 1人目の相手だけは、パリィと回避を1つずつ覚えられる順に攻撃する
            if (Foe.Floor == 1) { if (Parries < 1) pattern = firstLesson; else if (!seenRed && Parries > 1) pattern = redLesson; }
            patternIndex = 0;
            SetFoe(FoeState.Tell);
            Emit(DuelEventType.FoeTell, FoeMid(2.3f), pattern[0] == FoeAttack.Red ? 1 : 0);
        }

        void StepBeam()
        {
            Drift(3);
            float old = beamLeft;
            beamLeft -= Dt;
            BeamFrom = FoeMuzzle;
            if (beamLeft > .95f) BeamTarget = Vec3.Lerp(BeamTarget, HeroMid(), 1 - MathF.Exp(-7 * Dt));
            if (old > .65f && beamLeft <= .65f) Emit(DuelEventType.FoeBeam, BeamFrom, 1);
            if (BeamFiring && !beamHit && Invulnerable <= 0)
            {
                var end = BeamTarget + (BeamTarget - BeamFrom).Normalized * 60;
                if (Vec3.SegmentDistance(BeamFrom, end, HeroMid()) < 1.7f) { beamHit = true; HurtHero(20, true); }
            }
            if (beamLeft <= 0) ToFar(rng.Range(1, 1.8f));
        }

        void Strike()
        {
            staggerCount = 0;
            CurrentFoeAttack = pattern[patternIndex];
            foeAttack = FoeAttackData.Get(CurrentFoeAttack);
            foeAttackTime = 0; foeStruck = false;
            foeAttackSpeed = Phase2 && !foeAttack.Unparryable ? 1.15f : 1;
            if (foeAttack.Unparryable) seenRed = true;
            SetFoe(FoeState.Attack);
        }

        void StepAttack()
        {
            float h = foeAttack.Hit; bool red = foeAttack.Unparryable;
            if (foeAttackTime < h)
                Go(HeroPos - Away * (red && foeAttackTime < h - .1f ? 8 : 5), red && foeAttackTime >= h - .16f ? 22 : 9);
            else foeVelocity = Vec3.Zero;

            if (!foeStruck && foeAttackTime >= h)
            {
                foeStruck = true;
                if (Distance < 8.2f && ResolveStrike(red)) return;
                if (Finished) return;
            }
            if (foeAttackTime < h + (patternIndex < pattern.Length - 1 ? .2f : .62f)) return;
            if (++patternIndex < pattern.Length) Strike();
            else ToFar(Phase2 ? rng.Range(1.1f, 2.1f) : rng.Range(1.7f, 3));
        }

        /// <summary>敵の攻撃が届いた瞬間。体勢を崩したらtrue。</summary>
        bool ResolveStrike(bool red)
        {
            float since = Time - parryAt;
            bool parrying = State == HeroState.Parry;
            if (!red && parrying && since < ParryWindow) return ParrySuccess(true);
            if (!red && Time - replicaParryAt < .26f) return ParrySuccess(false);
            if (!red && parrying && since < .46f)
            {
                Hp = MathF.Max(1, Hp - 4); TookDamage = true; ComboCount = 0;
                Emit(DuelEventType.ParryTooEarly, ClashPoint);
            }
            else if (Invulnerable > 0)
            {
                if (State != HeroState.Dodge) return false;
                Dodges++; Chain(); AddGauge(5);
                if (Stats.Body == Frame.Swift) { InsightTime = 3; HitStop(.22f, .12f); }
                Emit(DuelEventType.Dodged, HeroMid());
            }
            else HurtHero(foeAttack.Damage * FoeArmPower, true);
            return false;
        }
    }
}
