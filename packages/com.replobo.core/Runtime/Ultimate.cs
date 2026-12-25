namespace Replobo.Core
{
    /// <summary>必殺技1つ分の時間割。胴の型で決まる。</summary>
    public sealed class Ultimate
    {
        public struct Cut { public float At, Angle; public Move Move; }

        public string Name = "";
        public Cut[] Cuts = { };
        public float FinishAt, End, FinishDamage, FinishHeight, FinishSpeed, FinishPull, CutPower = 1, CutSpeed;
        public Move FinishMove;
        /// <summary>砲撃型だけ。この間、0.1秒ごとに BeamDamage を与える。</summary>
        public bool IsBeam;
        public const float BeamFrom = 1.25f, BeamTo = 2.35f, BeamTick = .1f, BeamDamage = 22;

        static Cut C(float at, float angle, Move m) => new Cut { At = at, Angle = angle, Move = m };

        static readonly Ultimate[] table = Build();

        public static Ultimate Get(Frame body) => table[(int)body];

        static Ultimate[] Build()
        {
            var order = new[] { Move.Slash1, Move.Slash2, Move.Slash3, Move.Slash2 };
            var many = new Cut[14];
            for (int i = 0; i < many.Length; i++) many[i] = C(.78f + i * .11f, i * 2.4f % 6.283f, order[i % 4]);
            return new[]
            {
                new Ultimate
                {
                    Name = "共鳴連斬", FinishAt = 1.95f, End = 2.75f, FinishDamage = 190, FinishHeight = 2.6f, FinishMove = Move.Slash4, FinishSpeed = .9f, FinishPull = 5, CutSpeed = 1.5f,
                    Cuts = new[] { C(.8f, 2.2f, Move.Slash1), C(.98f, 4.5f, Move.Slash2), C(1.16f, .9f, Move.Rising), C(1.34f, 3.4f, Move.Slash2), C(1.52f, 5.4f, Move.Slash1), C(1.7f, 1.7f, Move.Spin) },
                },
                new Ultimate
                {
                    Name = "重力天墜", FinishAt = 1.62f, End = 2.9f, FinishDamage = 285, FinishHeight = 17, FinishMove = Move.Slash4, FinishSpeed = .72f, FinishPull = 7, CutSpeed = 1.3f,
                    Cuts = new[] { C(.8f, 2.7f, Move.Rising), C(1.2f, .5f, Move.Rising) },
                },
                new Ultimate
                {
                    Name = "残光百連", FinishAt = 2.36f, End = 3.1f, FinishDamage = 200, FinishHeight = .4f, FinishMove = Move.Slash3, FinishSpeed = .8f, FinishPull = 9, CutPower = .4f, CutSpeed = 2.6f,
                    Cuts = many,
                },
                new Ultimate { Name = "全砲門斉射", IsBeam = true, End = 3, FinishDamage = 70 },
            };
        }
    }
}
