namespace Replobo.Core
{
    /// <summary>敵の攻撃の種類。Redは赤い輪で、弾けない。</summary>
    public enum FoeAttack { Slash1, Slash2, Red }

    /// <summary>敵の攻撃1つの時間割。Hitは当たる瞬間、Afterは当たった後に次へ移るまで。</summary>
    public struct FoeAttackData
    {
        public float Hit, Damage;
        public bool Unparryable;

        public static FoeAttackData Get(FoeAttack a)
        {
            switch (a)
            {
                case FoeAttack.Slash1: return new FoeAttackData { Hit = .56f, Damage = 11 };
                case FoeAttack.Slash2: return new FoeAttackData { Hit = .5f, Damage = 11 };
                default: return new FoeAttackData { Hit = .74f, Damage = 20, Unparryable = true };
            }
        }
    }

    /// <summary>相手1体分の強さ。</summary>
    public sealed class FoeSpec
    {
        public string Name = "黒鋼機 ヴァルグ";
        public int Floor = 1;
        public float Hp = 2800, HpScale = 1, DamageScale = 1;
        public float[] PartHp = { 330, 380, 460, 400, 340 };
        public FoeAttack[][] Patterns =
        {
            new[] { FoeAttack.Slash1 },
            new[] { FoeAttack.Slash1, FoeAttack.Slash2 },
            new[] { FoeAttack.Slash2, FoeAttack.Slash1 },
            new[] { FoeAttack.Red },
            new[] { FoeAttack.Slash1, FoeAttack.Slash2, FoeAttack.Slash1 },
        };
        /// <summary>HPが半分を切った後の攻撃。</summary>
        public FoeAttack[][] Patterns2 =
        {
            new[] { FoeAttack.Slash1, FoeAttack.Slash2, FoeAttack.Slash1 },
            new[] { FoeAttack.Slash2, FoeAttack.Slash1, FoeAttack.Red },
            new[] { FoeAttack.Slash1, FoeAttack.Slash2 },
            new[] { FoeAttack.Red, FoeAttack.Slash1 },
            new[] { FoeAttack.Slash1, FoeAttack.Slash2, FoeAttack.Slash1, FoeAttack.Slash2 },
        };

        public static FoeSpec Valg() => new FoeSpec();
    }
}
