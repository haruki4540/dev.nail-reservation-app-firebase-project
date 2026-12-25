namespace Replobo.Core
{
    public enum Move { Slash1, Slash2, Slash3, Slash4, Heavy, Slam, Rising, Spin, Thrust, PointBlank }
    public enum HitEffect { None, Push, Slam, Launch, Pierce }
    public enum AttackButton { Light, Heavy, Shot }

    /// <summary>技1つ分の値。時間は秒で、速さ1倍の時。</summary>
    public sealed class MoveData
    {
        public string Name = "";
        public float Damage, Poise, Length;
        public float[] Hits = { };
        public bool IsHeavy;
        public HitEffect Effect;
        public BodyPart Aim;
    }

    public static class Moves
    {
        static readonly MoveData[] table =
        {
            M("一段目",     12, 1.5f, .44f, false, HitEffect.None,   BodyPart.LeftArm,  .17f),
            M("二段目",     12, 1.5f, .46f, false, HitEffect.None,   BodyPart.RightArm, .17f),
            M("三段目",     15, 2,    .42f, false, HitEffect.None,   BodyPart.RightArm, .15f),
            M("四段目",     30, 5,    .86f, true,  HitEffect.Push,   BodyPart.Head,     .39f),
            M("強斬り",     27, 8,    .74f, true,  HitEffect.Push,   BodyPart.Head,     .31f),
            M("叩き落とし", 34, 9,    .74f, true,  HitEffect.Slam,   BodyPart.Head,     .31f),
            M("昇り斬り",   17, 4,    .60f, true,  HitEffect.Launch, BodyPart.Legs,     .20f),
            M("回転斬り",   17, 4,    .80f, true,  HitEffect.None,   BodyPart.Legs,     .22f, .42f),
            M("突き抜け",   15, 3,    .82f, true,  HitEffect.Pierce, BodyPart.Wings,    .25f, .33f, .41f),
            M("零距離砲",   26, 6,    .50f, true,  HitEffect.Push,   BodyPart.LeftArm,  .17f),
        };

        static MoveData M(string name, float dmg, float poise, float len, bool heavy, HitEffect fx, BodyPart aim, params float[] hits)
            => new MoveData { Name = name, Damage = dmg, Poise = poise, Length = len, IsHeavy = heavy, Effect = fx, Aim = aim, Hits = hits };

        public static MoveData Get(Move m) => table[(int)m];
    }

    /// <summary>連続技のどこにいるか。</summary>
    public enum ComboStage { None, Light1, Light2, Light3, Rising, End }

    public static class Combo
    {
        /// <summary>次につながる技。つながらなければfalse。</summary>
        public static bool TryNext(ComboStage stage, AttackButton button, out Move move, out ComboStage next)
        {
            move = Move.Slash1; next = ComboStage.End;
            if (stage == ComboStage.None || stage == ComboStage.End) return false;
            if (button == AttackButton.Shot) { move = Move.PointBlank; return true; }
            bool light = button == AttackButton.Light;
            switch (stage)
            {
                case ComboStage.Light1:
                    move = light ? Move.Slash2 : Move.Rising; next = light ? ComboStage.Light2 : ComboStage.Rising; return true;
                case ComboStage.Light2:
                    move = light ? Move.Slash3 : Move.Spin; next = light ? ComboStage.Light3 : ComboStage.End; return true;
                case ComboStage.Light3:
                    move = light ? Move.Slash4 : Move.Thrust; return true;
                default:
                    move = light ? Move.Slash1 : Move.Slam; next = light ? ComboStage.Light1 : ComboStage.End; return true;
            }
        }
    }
}
