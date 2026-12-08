import type { ChessRiskMove, ChessRiskResponse } from "@/lib/chessRiskTypes";
import styles from "./game.module.css";
import riskStyles from "./RiskAnalysis.module.css";

const WIDTH = 900;
const HEIGHT = 330;
const PAD_X = 48;
const PAD_TOP = 24;
const PAD_BOTTOM = 42;

function pointX(index: number, count: number): number {
  if (count <= 1) return WIDTH / 2;
  return PAD_X + (index / (count - 1)) * (WIDTH - PAD_X * 2);
}

function pointY(percent: number): number {
  const inner = HEIGHT - PAD_TOP - PAD_BOTTOM;
  return PAD_TOP + (1 - Math.max(0, Math.min(100, percent)) / 100) * inner;
}

function polyline(moves: ChessRiskMove[], metric: "risk_h1_percent" | "risk_h3_percent") {
  return moves
    .map((move, index) => `${pointX(index, moves.length)},${pointY(move[metric])}`)
    .join(" ");
}

function formatMove(move: ChessRiskMove): string {
  return `${move.move_number}.${move.move_san}`;
}

function RiskChart({ moves, thresholdCp }: { moves: ChessRiskMove[]; thresholdCp: number }) {
  const tickValues = [0, 25, 50, 75, 100];
  const labelEvery = Math.max(1, Math.ceil(moves.length / 8));

  return (
    <div className={riskStyles.chartWrap}>
      <svg
        className={riskStyles.chart}
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label="График персонального риска серьёзной ошибки по ходу партии"
      >
        {tickValues.map((tick) => {
          const y = pointY(tick);
          return (
            <g key={tick}>
              <line className={riskStyles.gridLine} x1={PAD_X} x2={WIDTH - PAD_X} y1={y} y2={y} />
              <text className={riskStyles.axisLabel} x={PAD_X - 10} y={y + 4} textAnchor="end">
                {tick}%
              </text>
            </g>
          );
        })}

        <polyline className={riskStyles.h3Line} fill="none" points={polyline(moves, "risk_h3_percent")} />
        <polyline className={riskStyles.h1Line} fill="none" points={polyline(moves, "risk_h1_percent")} />

        {moves.map((move, index) => {
          const x = pointX(index, moves.length);
          const y = pointY(move.risk_h3_percent);
          const serious = move.eval_loss_cp >= thresholdCp;
          return (
            <g key={`${move.ply}-${move.move_uci}`}>
              <circle className={riskStyles.h3Point} cx={x} cy={y} r={serious ? 5 : 3.5} />
              {serious ? (
                <>
                  <line className={riskStyles.mistakeMark} x1={x - 6} x2={x + 6} y1={y - 6} y2={y + 6} />
                  <line className={riskStyles.mistakeMark} x1={x + 6} x2={x - 6} y1={y - 6} y2={y + 6} />
                </>
              ) : null}
              {index % labelEvery === 0 || index === moves.length - 1 ? (
                <text className={riskStyles.moveLabel} x={x} y={HEIGHT - 13} textAnchor="middle">
                  {move.move_number}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function RiskAnalysis({ risk }: { risk: ChessRiskResponse | null }) {
  if (!risk || !risk.supported || risk.status === "none") return null;

  if (risk.status === "pending" || risk.status === "running") {
    return (
      <section className={styles.panel}>
        <h2 className={styles.panelTitle}>Персональный ML-анализ</h2>
        <p className={riskStyles.statusText}>
          Анализ риска ошибок выполняется после партии. Результат появится здесь автоматически.
        </p>
      </section>
    );
  }

  if (risk.status === "failed") {
    return (
      <section className={styles.panel}>
        <h2 className={styles.panelTitle}>Персональный ML-анализ</h2>
        <p className={riskStyles.statusText}>Анализ этой партии временно недоступен.</p>
      </section>
    );
  }

  if (!risk.summary || risk.moves.length === 0) return null;

  const topMoves = [...risk.moves]
    .sort((a, b) => b.risk_h3_percent - a.risk_h3_percent)
    .slice(0, 3);

  return (
    <section className={styles.panel}>
      <div className={riskStyles.head}>
        <div>
          <h2 className={styles.panelTitle}>Персональный ML-анализ риска</h2>
          <p className={riskStyles.intro}>
            Модель V3 обучена только на моих партиях. H1 — риск серьёзной ошибки на текущем ходе,
            H3 — в пределах трёх моих ходов.
          </p>
        </div>
        <span className={riskStyles.modelBadge}>{risk.model_version || "v3"}</span>
      </div>

      <div className={riskStyles.stats}>
        <div>
          <span>Позиций</span>
          <strong>{risk.summary.analysed_own_moves}</strong>
        </div>
        <div>
          <span>Ошибок ≥ {risk.threshold_cp} cp</span>
          <strong>{risk.summary.serious_mistakes}</strong>
        </div>
        <div>
          <span>Пиковый H3</span>
          <strong>{risk.summary.max_h3_percent.toFixed(1)}%</strong>
        </div>
        <div>
          <span>Пик на ходе</span>
          <strong>{risk.summary.max_h3_move_number}</strong>
        </div>
      </div>

      <div className={riskStyles.legend} aria-hidden>
        <span><i className={riskStyles.legendH3} /> H3: ближайшие 3 хода</span>
        <span><i className={riskStyles.legendH1} /> H1: текущий ход</span>
        <span><i className={riskStyles.legendMistake} /> Фактическая серьёзная ошибка</span>
      </div>

      <RiskChart moves={risk.moves} thresholdCp={risk.threshold_cp} />

      <div className={riskStyles.topMoves}>
        <h3>Самые рискованные позиции</h3>
        <div className={riskStyles.topGrid}>
          {topMoves.map((move) => (
            <article key={move.ply} className={riskStyles.topCard}>
              <strong>{formatMove(move)}</strong>
              <span>H3 {move.risk_h3_percent.toFixed(1)}%</span>
              <small>
                Потеря оценки: {Math.round(move.eval_loss_cp)} cp
                {move.actual_h3 ? " · ошибка в горизонте H3" : ""}
              </small>
            </article>
          ))}
        </div>
      </div>

      <p className={riskStyles.footnote}>
        Это пост-анализ завершённой партии, а не подсказка во время игры. Вероятность показывает
        персональный риск по историческим партиям и не означает, что ошибка обязательно произойдёт.
      </p>
    </section>
  );
}
