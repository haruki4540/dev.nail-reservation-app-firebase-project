using System;
using System.Collections.Generic;

namespace Replobo.Core
{
    /// <summary>
    /// 1対1の戦闘。1回の Step で 1/60 秒だけ進む。同じ種と同じ操作なら、必ず同じ結果になる。
    /// 数値は prototype/stage1.html の一騎打ちから移した。
    /// </summary>
    public sealed partial class DuelSim
    {
        public const float Dt = 1f / 60;
        // 敵の方を狭くして、端に押し込んでも自機の斬り込みが必ず届くようにする
        const float ArenaHero = 54, ArenaFoe = 47, BaseHp = 100;

        readonly Rng rng;
        readonly List<Projectile> heroShots = new List<Projectile>(), foeShots = new List<Projectile>();
        readonly MoveRecord record = new MoveRecord(), replay = new MoveRecord();
        readonly List<DuelEvent> events = new List<DuelEvent>();
        DuelInput input;

        public MechStats Stats { get; }
        public FoeSpec Foe { get; }
        public IReadOnlyList<Projectile> HeroShots => heroShots;
        public IReadOnlyList<Projectile> FoeShots => foeShots;
        /// <summary>直前の Step で起きたこと。</summary>
        public List<DuelEvent> Events => events;

        // 全体
        public float Time { get; private set; }
        public bool Won { get; private set; }
        public bool Lost { get; private set; }
        public bool Finished => Won || Lost;
        /// <summary>敵から自機への、水平な向き。</summary>
        public Vec3 Away { get; private set; } = new Vec3(0, 0, -1);
        /// <summary>自機が敵を向いた時の右。</summary>
        public Vec3 Right => new Vec3(-Away.Z, 0, Away.X);
        public float Distance => Vec3.Distance(HeroPos, FoePos);

        // 自機
        public Vec3 HeroPos { get; private set; }
        public Vec3 HeroVelocity { get; private set; }
        public float Hp { get; private set; }
        public PartHealth HeroParts { get; }
        public HeroState State { get; private set; }
        public float StateTime { get; private set; }
        public Move CurrentMove { get; private set; }
        public float MoveTime { get; private set; }
        public float MoveSpeed { get; private set; }
        public ComboStage Stage { get; private set; }
        public float Gauge { get; private set; }
        public int Replicas { get; private set; }
        public int MaxReplicas { get; }
        public float InsightTime { get; private set; }
        public bool CanShoot => !HeroParts.IsBroken(BodyPart.LeftArm);
        public float Invulnerable { get; private set; }

        // 成績
        public int ComboCount { get; private set; }
        public int MaxCombo { get; private set; }
        public int Parries { get; private set; }
        public int Dodges { get; private set; }
        public int Resonances { get; private set; }
        public int PartsBroken { get; private set; }
        public bool TookDamage { get; private set; }

        // レプリカ
        public bool ReplicaActive => replayAt >= 0;
        public Vec3 ReplicaPos { get; private set; }

        float comboTime, dodgeWait, fireWait, cannonWait, bufferTime, parryAt = -99, lastOwnHit = -99, lastReplicaHit = -99, lastResonance = -99, replicaParryAt = -99, twinTime;
        bool buffered, twinWaiting;
        AttackButton bufferButton;
        Move dashInto, twinMove;
        Vec3 dodgeDir, walk;
        int hitIndex, gain, replayAt = -1, replicaSide = -1, ultIndex, ultPhase;
        bool ultPending;
        Vec3 ultAway;
        float beamAt;

        public DuelSim(MechBuild build, FoeSpec foe, int seed, Upgrades upgrades = null, DuelCarry carry = null)
        {
            Stats = MechStats.From(build, upgrades);
            Foe = foe;
            rng = new Rng(seed);
            bool spare = Stats.Trait == Trait.SpareReplica;
            MaxReplicas = spare ? 4 : 3;
            Replicas = carry != null && carry.Replicas >= 0 ? Math.Min(carry.Replicas, MaxReplicas) : spare ? 3 : 2;
            Hp = carry?.Hp ?? BaseHp;
            Gauge = Math.Clamp(carry?.Gauge ?? 0, 0, 100);
            HeroParts = new PartHealth(Stats.PartHp);
            if (carry?.Parts != null)
                foreach (BodyPart p in Enum.GetValues(typeof(BodyPart)))
                    if (HeroParts.Damage(p, HeroParts.Max(p) - carry.Parts.Hp(p) / carry.Parts.Max(p) * HeroParts.Max(p))) WeakenHero(p);
            FoeHp = FoeMaxHp = foe.Hp * foe.HpScale;
            FoeParts = new PartHealth(foe.PartHp, foe.HpScale);
            HeroPos = new Vec3(0, 0, -8);
            FoePos = new Vec3(0, 0, 8);
            farTarget = FoePos;
        }

        public DuelCarry Carry() => new DuelCarry { Hp = Hp, Gauge = Gauge, Replicas = Replicas, Parts = HeroParts };

        public DuelResult Result() => new DuelResult
        {
            Floor = Foe.Floor, Seconds = Time, Resonances = Resonances, Parries = Parries, Dodges = Dodges,
            PartsBroken = PartsBroken, MaxCombo = MaxCombo, NoDamage = !TookDamage,
        };

        public void Step(DuelInput now)
        {
            events.Clear();
            if (Finished) return;
            input = now;
            ReadButtons();

            Time += Dt; StateTime += Dt; Invulnerable -= Dt; comboTime -= Dt;
            if (comboTime < 0) ComboCount = 0;
            cannonWait -= Dt; dodgeWait -= Dt; InsightTime -= Dt;
            if (buffered && (bufferTime -= Dt) < 0) buffered = false;
            if (twinWaiting && (twinTime -= Dt) < 0)
            {
                twinWaiting = false;
                if (Distance < 10 && FoeMode != FoeState.Roar) HitFoe(Moves.Get(twinMove).IsHeavy ? Move.Slash1 : twinMove, HitSource.Hero, Stats.TwinHit);
                if (Finished) return;
            }
            var flat = (HeroPos - FoePos).Flat;
            if (flat.Length > (State == HeroState.Ultimate ? .32f : .8f)) Away = flat.Normalized;

            var before = HeroPos;
            StepHero();
            if (Finished) return;
            KeepApart();
            HeroVelocity = (HeroPos - before) * (1 / Dt);
            StepFoe();
            if (Finished) return;
            record.Add(new MoveRecord.Entry { Offset = HeroPos - FoePos });
            StepReplica();
            if (Finished) return;
            StepShots();
            MoveTime += Dt * MoveSpeed;
            foeAttackTime += Dt * foeAttackSpeed;
        }

        void Emit(DuelEventType t, Vec3 at = default, float value = 0, Move move = default, BodyPart part = default, HitSource source = default)
            => events.Add(new DuelEvent { Type = t, Position = at, Value = value, Move = move, Part = part, Source = source });
        void HitStop(float seconds, float scale) => events.Add(new DuelEvent { Type = DuelEventType.HitStop, Value = seconds, Scale = scale });

        Vec3 HeroMid(float y = 1.2f) => HeroPos.WithY(HeroPos.Y + y);
        Vec3 FoeMid(float y = 1.2f) => FoePos.WithY(FoePos.Y + y);
        Vec3 ClashPoint => Vec3.Lerp(HeroMid(1.5f), FoeMid(1.6f), .42f);

        // ───────── ボタン
        void ReadButtons()
        {
            if (input.Parry) TryParry();
            if (input.Dodge) TryDodge();
            if (input.Light) Attack(AttackButton.Light);
            if (input.Heavy) Attack(AttackButton.Heavy);
            if (input.ShootPressed && State == HeroState.Cut) Attack(AttackButton.Shot);
            if (input.Replica) TryReplica();
            if (input.Ultimate) TryUltimate();
        }

        void Enter(HeroState s) { State = s; StateTime = 0; }

        void Attack(AttackButton b)
        {
            if (b == AttackButton.Shot && !CanShoot) return;
            if (State == HeroState.Idle || State == HeroState.ParryHit || State == HeroState.Dodge && StateTime > .2f) Begin(b);
            else if (State != HeroState.Ultimate) { buffered = true; bufferButton = b; bufferTime = .45f; }
        }

        void Begin(AttackButton b)
        {
            buffered = false;
            bool heavy = b == AttackButton.Heavy;
            float d = Distance;
            var m = !heavy ? Move.Slash1 : d > 9 + Stats.Reach ? Move.Thrust : FoeMode == FoeState.Air ? Move.Slam : Move.Heavy;
            Stage = heavy ? ComboStage.End : ComboStage.Light1;
            if (m != Move.Thrust && d > 6.6f + Stats.Reach) { Enter(HeroState.Dash); dashInto = m; }
            else Swing(m);
        }

        void Swing(Move m)
        {
            Enter(HeroState.Cut);
            CurrentMove = m; hitIndex = 0; MoveTime = 0;
            MoveSpeed = m == Move.PointBlank ? 1 : Stats.Speed;
            Emit(DuelEventType.Swing, HeroMid(), 0, m);
        }

        void TryParry()
        {
            if (State == HeroState.Ultimate || State == HeroState.Hurt && StateTime < .22f || State == HeroState.Parry && StateTime < .3f) return;
            if (State == HeroState.Cut && MoveTime > .1f && MoveTime < Moves.Get(CurrentMove).Hits[0] + .03f) return;
            Enter(HeroState.Parry);
            parryAt = Time;
            record.MarkParry();
            Deflect(HeroMid(), true);
        }

        void TryDodge()
        {
            if (dodgeWait > 0 || State == HeroState.Ultimate || State == HeroState.Hurt && StateTime < .2f) return;
            dodgeWait = Stats.DodgeCooldown;
            Enter(HeroState.Dodge);
            Stage = ComboStage.None; buffered = false;
            float l = MathF.Sqrt(input.X * input.X + input.Y * input.Y);
            dodgeDir = l < .2f ? Away : Right * (input.X / l) - Away * (input.Y / l);
            Invulnerable = MathF.Max(Invulnerable, .36f);
        }

        void TryReplica()
        {
            if (Replicas <= 0 || ReplicaActive || record.Count < 30 || State == HeroState.Ultimate) return;
            Replicas--;
            replay.CopyFrom(record);
            replayAt = 0;
            replicaSide = -replicaSide;
            Emit(DuelEventType.ReplicaStart, HeroMid());
        }

        void TryUltimate()
        {
            if (Gauge < 100 || FoeMode == FoeState.Roar) return;
            if (State != HeroState.Idle && State != HeroState.Cut && State != HeroState.ParryHit && State != HeroState.Dodge) return;
            Gauge = 0;
            Enter(HeroState.Ultimate);
            ultIndex = ultPhase = 0; ultPending = false; ultAway = Away; beamAt = Ultimate.BeamFrom;
            Stage = ComboStage.None; buffered = twinWaiting = false;
            foeShots.Clear();
            replayAt = -1;
            SetFoe(FoeState.Captured);
            Emit(DuelEventType.UltimateStart, HeroMid());
        }

        // ───────── 自機の動き
        void StepHero()
        {
            var front = FoePos + Away * (4.6f + Stats.Reach * .5f);
            switch (State)
            {
                case HeroState.Ultimate: StepUltimate(); return;
                case HeroState.Dash:
                {
                    var to = front - HeroPos; float l = to.Length;
                    HeroPos += to.Normalized * MathF.Min(l, 60 * Stats.Move * Dt);
                    if (l < 1.4f) Swing(dashInto); else if (StateTime > .9f) Enter(HeroState.Idle);
                    break;
                }
                case HeroState.Cut: StepCut(front); break;
                case HeroState.Parry: if (StateTime > .44f) Enter(HeroState.Idle); break;
                case HeroState.ParryHit:
                    if (buffered) Begin(bufferButton); else if (StateTime > .34f) Enter(HeroState.Idle);
                    break;
                case HeroState.Hurt:
                    HeroPos += Away * (Dt * 11 * MathF.Max(0, 1 - StateTime * 2.4f));
                    if (StateTime > .45f) Enter(HeroState.Idle);
                    break;
                case HeroState.Dodge:
                    HeroPos += dodgeDir * (38 * Stats.Move * MathF.Max(0, 1 - StateTime / .36f) * Dt);
                    if (StateTime > .34f) { Enter(HeroState.Idle); if (buffered) Begin(bufferButton); }
                    break;
            }
            if (Finished) return;
            if (State == HeroState.Idle) Walk(); else walk = walk * .9f;
        }

        void StepCut(Vec3 front)
        {
            var mv = Moves.Get(CurrentMove);
            float last = mv.Hits[mv.Hits.Length - 1];
            bool thrust = CurrentMove == Move.Thrust;
            if (MoveTime < last + .03f && (!thrust || MoveTime > .13f))
            {
                var to = front - HeroPos; float l = to.Length;
                if (l > .01f) HeroPos += to * MathF.Min(1 - MathF.Exp(-(thrust ? 26 : 16) * Dt), 95 * Dt / l);
            }
            while (hitIndex < mv.Hits.Length && MoveTime >= mv.Hits[hitIndex])
            {
                hitIndex++;
                record.MarkHit(CurrentMove);
                bool blast = CurrentMove == Move.PointBlank;
                if (Distance >= (blast ? 12 : thrust ? 10 : 8) + Stats.Reach) continue;
                HitFoe(CurrentMove, HitSource.Hero, 1);
                if (Finished) return;
                if (Stats.TwinHit > 0 && !blast) { twinWaiting = true; twinTime = .075f; twinMove = CurrentMove; }
            }
            if (buffered && MoveTime > last + .075f && Distance < 11 && Combo.TryNext(Stage, bufferButton, out var next, out var stage))
            {
                Stage = stage; buffered = false; Swing(next);
            }
            else if (MoveTime >= mv.Length || Stage == ComboStage.End && buffered && MoveTime > last + .26f)
            {
                Enter(HeroState.Idle); Stage = ComboStage.None;
                bool go = buffered && bufferButton != AttackButton.Shot;
                buffered = false;
                if (go) Begin(bufferButton);
            }
        }

        void Walk()
        {
            var want = Right * (input.X * 14 * Stats.Move) - Away * (input.Y * 14 * Stats.Move);
            if (input.Rise) want.Y = 13;
            else if (MathF.Abs(input.X) + MathF.Abs(input.Y) < .1f || HeroPos.Y > FoePos.Y + 6)
                want.Y = FoeMode == FoeState.Air ? 0 : Math.Clamp((FoePos.Y - HeroPos.Y) * 1.1f, -9, 9);
            walk = Vec3.Lerp(walk, want, 1 - MathF.Exp(-8 * Dt));
            HeroPos += walk * Dt;

            fireWait -= Dt;
            if (!input.Shoot || !CanShoot || fireWait >= 0) return;
            var muzzle = HeroMid(1.3f) - Away * 1.6f;
            var aim = (FoeMid() + rng.Spread(.25f) - muzzle).Normalized;
            switch (Stats.Gun)
            {
                case Gun.Rapid: fireWait = .15f; Fire(muzzle, aim * 150, 3.2f, 1.2f); break;
                case Gun.Beam: fireWait = .85f; Fire(muzzle, aim * 230, 21, 1); break;
                default: fireWait = .5f; for (int i = 0; i < 8; i++) Fire(muzzle, (aim + rng.Spread(.065f)) * 130, 2.6f, .24f); break;
            }
            if (Stats.Body == Frame.Gunner && cannonWait < 0)
            {
                cannonWait = 1.5f;
                for (int i = -1; i <= 1; i += 2) { var p = HeroMid(2.4f) + Right * (i * .9f); Fire(p, (FoeMid() - p).Normalized * 190, 15, 1.2f); }
            }
            Emit(DuelEventType.HeroShot, muzzle);
        }

        void Fire(Vec3 p, Vec3 v, float damage, float life)
            => heroShots.Add(new Projectile { Position = p, Velocity = v, Damage = damage, Life = life, Source = HitSource.Gun });

        void KeepApart()
        {
            var d = HeroPos - FoePos;
            if (d.Length < 4 && State != HeroState.Ultimate) HeroPos = FoePos + (d.SqrLength > 1e-4f ? d.Normalized : Away) * 4;
            HeroPos = HeroPos.ClampLength(ArenaHero);
            FoePos = FoePos.ClampLength(ArenaFoe);
        }

        // ───────── 必殺技
        void StepUltimate()
        {
            var u = Ultimate.Get(Stats.Body); float t = StateTime;
            Invulnerable = .5f;
            foeVelocity = Vec3.Zero;
            if (t < .75f) return;
            if (u.IsBeam)
            {
                HeroPos = FoePos + ultAway.RotatedY(.3f) * 10 + new Vec3(0, .6f, 0);
                while (beamAt < Ultimate.BeamTo && t >= beamAt)
                {
                    beamAt += Ultimate.BeamTick;
                    Chain(); Emit(DuelEventType.FoeHit, FoeMid(), Ultimate.BeamDamage, Move.PointBlank, default, HitSource.Gun);
                    if (HurtFoe(Ultimate.BeamDamage)) return;
                }
                if (t >= Ultimate.BeamTo && ultPhase == 0 && FinishBlow(u)) return;
            }
            else
            {
                while (ultIndex < u.Cuts.Length && t >= u.Cuts[ultIndex].At)
                {
                    var c = u.Cuts[ultIndex++];
                    HeroPos = FoePos + ultAway.RotatedY(-c.Angle).WithY(MathF.Sin(c.Angle * 2) * .35f) * 4.4f;
                    PlayUltMove(c.Move, u.CutSpeed); MoveTime = Moves.Get(c.Move).Hits[0] * .55f; ultPending = true;
                }
                if (ultPending && MoveTime >= Moves.Get(CurrentMove).Hits[0])
                {
                    ultPending = false;
                    HitFoe(Move.Slash1, HitSource.Hero, u.CutPower); if (Finished) return;
                    HitFoe(Move.Slash3, HitSource.Replica, u.CutPower); if (Finished) return;
                }
                if (t >= u.FinishAt && ultPhase == 0)
                {
                    ultPhase = 1; ultPending = false;
                    HeroPos = FoePos + ultAway * 5 + new Vec3(0, u.FinishHeight, 0);
                    PlayUltMove(u.FinishMove, u.FinishSpeed);
                }
                if (ultPhase == 1)
                {
                    HeroPos = Vec3.Lerp(HeroPos, FoePos + ultAway * 4.6f, 1 - MathF.Exp(-u.FinishPull * Dt));
                    if (MoveTime >= Moves.Get(CurrentMove).Hits[0] && FinishBlow(u)) return;
                }
                ReplicaPos = FoePos - (HeroPos - FoePos).Flat + new Vec3(0, HeroPos.Y - FoePos.Y, 0);
            }
            if (ultPhase != 2 || t <= u.End) return;
            Enter(HeroState.Idle);
            SetFoe(FoeState.Pushed);
            foeVelocity = Away * -34;
        }

        void PlayUltMove(Move m, float speed) { CurrentMove = m; MoveTime = 0; MoveSpeed = speed; Emit(DuelEventType.Swing, HeroPos, 0, m); }

        bool FinishBlow(Ultimate u)
        {
            ultPhase = 2;
            Emit(DuelEventType.UltimateFinish, FoeMid(), u.FinishDamage);
            HitStop(.32f, .05f);
            return HurtFoe(u.FinishDamage);
        }

        // ───────── レプリカ
        void StepReplica()
        {
            if (!ReplicaActive) return;
            if (++replayAt >= replay.Count) { replayAt = -1; Emit(DuelEventType.ReplicaEnd, ReplicaPos); return; }
            var e = replay[replayAt];
            ReplicaPos = FoePos + e.Offset.RotatedY(-replicaSide * 1.25f).ClampLength(13);
            if (e.Parry) { replicaParryAt = Time; Deflect(ReplicaPos.WithY(ReplicaPos.Y + 1.2f), false); }
            if (e.HasHit && Vec3.Distance(ReplicaPos, FoePos) < 10) HitFoe(e.Hit, HitSource.Replica, 1);
        }

        // ───────── 弾
        void StepShots()
        {
            var body = FoeMid();
            for (int i = 0; i < heroShots.Count; i++)
            {
                var s = heroShots[i]; var a = s.Position;
                s.Position += s.Velocity * Dt; s.Life -= Dt;
                bool hit = Vec3.SegmentDistance(a, s.Position, body) < 2;
                if (hit) s.Life = 0;
                heroShots[i] = s;
                if (hit) ShotHitsFoe(s);
                if (Finished) return;
            }
            var me = HeroMid(.8f);
            for (int i = 0; i < foeShots.Count; i++)
            {
                var s = foeShots[i];
                if (s.Life <= 0) continue;
                var a = s.Position;
                s.Position += s.Velocity * Dt; s.Life -= Dt;
                bool hit = Vec3.SegmentDistance(a, s.Position, me) < 1.35f;
                foeShots[i] = s;
                if (!hit) continue;
                if (State == HeroState.Parry && Time - parryAt < ParryWindow) Deflect(me, true);
                else if (Invulnerable <= 0) HurtHero(3, false);
                if (Finished) return;
                s.Life = 0; foeShots[i] = s;
            }
            heroShots.RemoveAll(s => s.Life <= 0);
            foeShots.RemoveAll(s => s.Life <= 0);
        }

        void Deflect(Vec3 center, bool own)
        {
            int n = 0;
            for (int i = 0; i < foeShots.Count; i++)
            {
                var s = foeShots[i];
                if (s.Life <= 0 || Vec3.Distance(s.Position, center) >= 5.4f) continue;
                n++;
                heroShots.Add(new Projectile { Position = s.Position, Velocity = (FoeMid() - s.Position).Normalized * 95, Damage = 9, Life = 2, Source = HitSource.Deflected });
                s.Life = 0; foeShots[i] = s;
                Emit(DuelEventType.BulletDeflected, s.Position);
            }
            if (n > 0 && own) { Chain(); AddGauge(n); parryAt = Time; }
        }

        // ───────── 数える
        void Chain() { ComboCount++; comboTime = 3.4f; if (ComboCount > MaxCombo) MaxCombo = ComboCount; }

        void AddGauge(float n)
        {
            float old = Gauge;
            Gauge = MathF.Min(100, Gauge + n * (Stats.Trait == Trait.UltCharge ? 1.35f : 1));
            if (old < 100 && Gauge >= 100) Emit(DuelEventType.GaugeFull, HeroMid());
        }

        void AddReplica() { if (Replicas < MaxReplicas) Replicas++; }
    }
}
