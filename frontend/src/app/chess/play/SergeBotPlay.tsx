"use client";

import { Chess, DEFAULT_POSITION, type Square } from "chess.js";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Chessboard } from "react-chessboard";
import { ApiError } from "@/lib/api";
import {
  getSergeBotConfig,
  postSergeBotMove,
  type SergeBotConfig,
  type SergeBotMode,
  type SergeBotTimeControl,
} from "@/lib/portfolio";
import styles from "./play.module.css";

type ColorChoice = "white" | "black" | "random";
type Side = "white" | "black";
type Phase = "setup" | "playing" | "ended";
type TimeControlId = "bullet" | "blitz" | "rapid";

const FALLBACK_MODES: SergeBotMode[] = [
  { id: "me", label: "Как я" },
  { id: "in_form", label: "Я в форме" },
  { id: "tilt", label: "Я в тильте" },
];

const FALLBACK_TIME_CONTROLS: SergeBotTimeControl[] = [
  { id: "bullet", label: "Пуля" },
  { id: "blitz", label: "Блиц" },
  { id: "rapid", label: "Рапид" },
];

const TIME_CONTROL_META: Record<
  TimeControlId,
  { clock: string; hint: string; initialMs: number; incrementMs: number }
> = {
  bullet: {
    clock: "1+0",
    hint: "Быстрые реакции: бот сильнее опирается на мои пулевые партии",
    initialMs: 60_000,
    incrementMs: 0,
  },
  blitz: {
    clock: "3+2",
    hint: "Обычный онлайн-блиц: смесь тактики и привычных схем",
    initialMs: 180_000,
    incrementMs: 2_000,
  },
  rapid: {
    clock: "10+0",
    hint: "Более спокойный контроль: ближе к рапид-решениям",
    initialMs: 600_000,
    incrementMs: 0,
  },
};

function asTimeControlId(value: string | undefined): TimeControlId {
  if (value === "bullet" || value === "blitz" || value === "rapid") {
    return value;
  }
  return "rapid";
}

function formatClock(ms: number): string {
  const clamped = Math.max(0, ms);
  const totalSec = Math.ceil(clamped / 1000);
  const minutes = Math.floor(totalSec / 60);
  const seconds = totalSec % 60;
  return `${minutes}:${seconds.toString().padStart(2, "0")}`;
}

const PIECES: Record<string, string> = {
  wK: "♔",
  wQ: "♕",
  wR: "♖",
  wB: "♗",
  wN: "♘",
  wP: "♙",
  bK: "♚",
  bQ: "♛",
  bR: "♜",
  bB: "♝",
  bN: "♞",
  bP: "♟",
};

function opposite(side: Side): Side {
  return side === "white" ? "black" : "white";
}

function resolveHumanColor(choice: ColorChoice): Side {
  if (choice === "random") {
    return Math.random() < 0.5 ? "white" : "black";
  }
  return choice;
}

function applyUci(game: Chess, uci: string) {
  const from = uci.slice(0, 2);
  const to = uci.slice(2, 4);
  const promotion = uci.length > 4 ? uci[4] : undefined;
  return game.move({ from, to, promotion: promotion || "q" });
}

function findKingSquare(game: Chess, color: "w" | "b"): Square | null {
  const board = game.board();
  for (let rank = 0; rank < 8; rank += 1) {
    for (let file = 0; file < 8; file += 1) {
      const piece = board[rank][file];
      if (piece?.type === "k" && piece.color === color) {
        return `${"abcdefgh"[file]}${8 - rank}` as Square;
      }
    }
  }
  return null;
}

/** Geometric / capture rules OK, but may still be illegal due to check/pin. */
function isPseudoLegalMove(game: Chess, from: Square, to: Square): boolean {
  const piece = game.get(from);
  if (!piece) return false;

  const probe = new Chess(game.fen());
  const board = probe.board();
  for (let rank = 0; rank < 8; rank += 1) {
    for (let file = 0; file < 8; file += 1) {
      const other = board[rank][file];
      if (other && other.color !== piece.color) {
        probe.remove(`${"abcdefgh"[file]}${8 - rank}` as Square);
      }
    }
  }

  return probe
    .moves({ square: from, verbose: true })
    .some((move) => move.to === to);
}

function classifyIllegalMove(
  game: Chess,
  from: string,
  to: string,
): "geometry" | "check" {
  if (isPseudoLegalMove(game, from as Square, to as Square)) {
    return "check";
  }
  return "geometry";
}

function sleep(ms: number) {
  return new Promise<void>((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

function gameResultLabel(game: Chess, humanColor: Side, resigned: boolean) {
  if (resigned) return "Вы сдались. Партия окончена.";
  if (game.isCheckmate()) {
    const winner = game.turn() === "w" ? "black" : "white";
    return winner === humanColor
      ? "Мат. Вы победили!"
      : "Мат. SergeBot победил.";
  }
  if (game.isDraw()) {
    if (game.isStalemate()) return "Пат. Ничья.";
    if (game.isThreefoldRepetition()) return "Троекратное повторение. Ничья.";
    if (game.isInsufficientMaterial()) return "Недостаточно материала. Ничья.";
    if (game.isDrawByFiftyMoves()) return "Правило 50 ходов. Ничья.";
    return "Ничья.";
  }
  return "Партия окончена.";
}

function FallbackBoard({
  fen,
  orientation,
  interactive,
  selected,
  flashSquare,
  onSquareClick,
}: {
  fen: string;
  orientation: Side;
  interactive: boolean;
  selected: string | null;
  flashSquare: string | null;
  onSquareClick: (square: string) => void;
}) {
  const game = useMemo(() => new Chess(fen), [fen]);
  const files =
    orientation === "white"
      ? ["a", "b", "c", "d", "e", "f", "g", "h"]
      : ["h", "g", "f", "e", "d", "c", "b", "a"];
  const ranks =
    orientation === "white"
      ? [8, 7, 6, 5, 4, 3, 2, 1]
      : [1, 2, 3, 4, 5, 6, 7, 8];

  return (
    <div className={styles.fallbackBoard} aria-label="Шахматная доска">
      {ranks.map((rank) =>
        files.map((file) => {
          const square = `${file}${rank}`;
          const piece = game.get(square as Square);
          const fileIndex = file.charCodeAt(0) - 97;
          const isLight = (fileIndex + rank) % 2 === 1;
          const glyph = piece
            ? PIECES[
                `${piece.color === "w" ? "w" : "b"}${piece.type.toUpperCase()}`
              ]
            : "";
          return (
            <button
              key={square}
              type="button"
              className={[
                styles.square,
                isLight ? styles.squareLight : styles.squareDark,
                selected === square ? styles.squareSelected : "",
                flashSquare === square ? styles.squareFlash : "",
                interactive ? "" : styles.squareMuted,
              ]
                .filter(Boolean)
                .join(" ")}
              onClick={() => {
                if (interactive) onSquareClick(square);
              }}
              disabled={!interactive}
              aria-label={square}
            >
              {glyph}
            </button>
          );
        }),
      )}
    </div>
  );
}

class ChessboardBoundary extends React.Component<
  { children: React.ReactNode; onError: () => void },
  { failed: boolean }
> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch() {
    this.props.onError();
  }

  render() {
    if (this.state.failed) return null;
    return this.props.children;
  }
}

export function SergeBotPlay() {
  const gameRef = useRef(new Chess());
  const [config, setConfig] = useState<SergeBotConfig | null>(null);
  const [configError, setConfigError] = useState<string | null>(null);
  const [loadingConfig, setLoadingConfig] = useState(true);

  const [mode, setMode] = useState("me");
  const [timeControl, setTimeControl] = useState<TimeControlId>("rapid");
  const [colorChoice, setColorChoice] = useState<ColorChoice>("white");
  const [humanColor, setHumanColor] = useState<Side>("white");
  const [phase, setPhase] = useState<Phase>("setup");
  const [fen, setFen] = useState<string>(DEFAULT_POSITION);
  const [plyCount, setPlyCount] = useState(0);
  const [thinking, setThinking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<string | null>(null);
  const [resigned, setResigned] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [copyOk, setCopyOk] = useState(false);
  const [useFallbackBoard, setUseFallbackBoard] = useState(false);
  const [squarePx, setSquarePx] = useState(56);
  const [flashSquare, setFlashSquare] = useState<string | null>(null);
  const [whiteClockMs, setWhiteClockMs] = useState(
    TIME_CONTROL_META.rapid.initialMs,
  );
  const [blackClockMs, setBlackClockMs] = useState(
    TIME_CONTROL_META.rapid.initialMs,
  );
  const [clockFlagged, setClockFlagged] = useState<Side | null>(null);
  const [paused, setPaused] = useState(false);
  const boardWrapRef = useRef<HTMLDivElement>(null);
  const requestIdRef = useRef(0);
  const flashTokenRef = useRef(0);
  const whiteClockRef = useRef(TIME_CONTROL_META.rapid.initialMs);
  const blackClockRef = useRef(TIME_CONTROL_META.rapid.initialMs);
  const turnRef = useRef<"w" | "b">("w");

  const modes = config?.modes?.length ? config.modes : FALLBACK_MODES;
  const timeControls = config?.time_controls?.length
    ? config.time_controls
    : FALLBACK_TIME_CONTROLS;

  useEffect(() => {
    const el = boardWrapRef.current;
    if (!el) return;

    const update = () => {
      const width = el.getBoundingClientRect().width;
      if (width > 0) {
        setSquarePx(Math.max(28, Math.floor(width / 8)));
      }
    };

    update();
    const observer = new ResizeObserver(update);
    observer.observe(el);
    return () => observer.disconnect();
  }, [phase, useFallbackBoard, loadingConfig]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoadingConfig(true);
      setConfigError(null);
      try {
        const data = await getSergeBotConfig();
        if (cancelled) return;
        setConfig(data);
        setMode(data.default_mode || data.modes?.[0]?.id || "me");
        setTimeControl(
          asTimeControlId(
            data.default_time_control || data.time_controls?.[0]?.id,
          ),
        );
      } catch (err) {
        if (cancelled) return;
        const message =
          err instanceof ApiError
            ? err.message
            : "Не удалось загрузить настройки SergeBot.";
        setConfigError(message);
        setConfig({
          enabled: false,
          modes: FALLBACK_MODES,
          default_mode: "me",
          time_controls: FALLBACK_TIME_CONTROLS,
          default_time_control: "rapid",
        });
      } finally {
        if (!cancelled) setLoadingConfig(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const blinkSquare = useCallback(async (square: string) => {
    const token = ++flashTokenRef.current;
    for (let i = 0; i < 2; i += 1) {
      if (token !== flashTokenRef.current) return;
      setFlashSquare(square);
      await sleep(140);
      if (token !== flashTokenRef.current) return;
      setFlashSquare(null);
      await sleep(110);
    }
  }, []);

  const signalIllegalMove = useCallback(
    (from: string, to: string) => {
      const game = gameRef.current;
      const reason = classifyIllegalMove(game, from, to);
      if (reason === "check") {
        const humanTurn = humanColor === "white" ? "w" : "b";
        const king = findKingSquare(game, humanTurn);
        void blinkSquare(king || from);
        return;
      }
      void blinkSquare(from);
    },
    [blinkSquare, humanColor],
  );

  const syncFromGame = useCallback(
    (game: Chess, human: Side, didResign = false) => {
      setFen(game.fen());
      setPlyCount(game.history().length);
      setSelected(null);
      turnRef.current = game.turn();
      if (game.isGameOver() || didResign) {
        setPhase("ended");
        setResult(gameResultLabel(game, human, didResign));
        setThinking(false);
      }
    },
    [],
  );

  const applyHumanIncrement = useCallback(() => {
    const inc = TIME_CONTROL_META[timeControl].incrementMs;
    if (inc <= 0) return;
    if (humanColor === "white") {
      whiteClockRef.current += inc;
      setWhiteClockMs(whiteClockRef.current);
    } else {
      blackClockRef.current += inc;
      setBlackClockMs(blackClockRef.current);
    }
  }, [humanColor, timeControl]);

  const flagLoss = useCallback(() => {
    setClockFlagged(humanColor);
    setPhase("ended");
    setThinking(false);
    setResult("Время вышло. Поражение.");
  }, [humanColor]);

  const requestBotMove = useCallback(
    async (
      game: Chess,
      human: Side,
      activeMode: string,
      activeTimeControl: TimeControlId,
    ) => {
      const botColor = opposite(human);
      const requestId = ++requestIdRef.current;
      setThinking(true);
      setError(null);
      try {
        let response;
        try {
          response = await postSergeBotMove({
            fen: game.fen(),
            mode: activeMode,
            bot_color: botColor,
            time_control: activeTimeControl,
          });
        } catch (firstErr) {
          // One retry for transient gateway/runtime blips (deploy, Stockfish restart).
          if (
            !(firstErr instanceof ApiError) ||
            (firstErr.status !== 502 && firstErr.status !== 503)
          ) {
            throw firstErr;
          }
          await sleep(450);
          if (requestId !== requestIdRef.current) return;
          response = await postSergeBotMove({
            fen: game.fen(),
            mode: activeMode,
            bot_color: botColor,
            time_control: activeTimeControl,
          });
        }
        if (requestId !== requestIdRef.current) return;
        try {
          applyUci(game, response.move);
        } catch {
          throw new Error(`Некорректный ход бота: ${response.move}`);
        }
        syncFromGame(game, human);
      } catch (err) {
        if (requestId !== requestIdRef.current) return;
        const message =
          err instanceof ApiError
            ? err.message
            : err instanceof Error
              ? err.message
              : "Ошибка при запросе хода бота.";
        setError(message);
      } finally {
        if (requestId === requestIdRef.current) {
          setThinking(false);
        }
      }
    },
    [syncFromGame],
  );

  useEffect(() => {
    if (phase !== "playing" || resigned || clockFlagged || paused) return;

    const humanTurn = humanColor === "white" ? "w" : "b";
    const intervalId = window.setInterval(() => {
      // Only the human clock runs; SergeBot has no visible/flagging timer.
      if (turnRef.current !== humanTurn) return;
      if (humanColor === "white") {
        const next = Math.max(0, whiteClockRef.current - 100);
        whiteClockRef.current = next;
        setWhiteClockMs(next);
        if (next <= 0) flagLoss();
      } else {
        const next = Math.max(0, blackClockRef.current - 100);
        blackClockRef.current = next;
        setBlackClockMs(next);
        if (next <= 0) flagLoss();
      }
    }, 100);

    return () => window.clearInterval(intervalId);
  }, [clockFlagged, flagLoss, humanColor, paused, phase, resigned]);

  const startGame = useCallback(async () => {
    requestIdRef.current += 1;
    const human = resolveHumanColor(colorChoice);
    const game = new Chess();
    gameRef.current = game;
    const initial = TIME_CONTROL_META[timeControl].initialMs;
    whiteClockRef.current = initial;
    blackClockRef.current = initial;
    turnRef.current = "w";
    setWhiteClockMs(initial);
    setBlackClockMs(initial);
    setClockFlagged(null);
    setPaused(false);
    setHumanColor(human);
    setPhase("playing");
    setResult(null);
    setResigned(false);
    setError(null);
    setCopyOk(false);
    setSelected(null);
    setFen(game.fen());
    setPlyCount(0);

    if (human === "black") {
      await requestBotMove(game, human, mode, timeControl);
    }
  }, [colorChoice, mode, requestBotMove, timeControl]);

  const undoMove = useCallback(() => {
    if (phase === "setup" || resigned || paused) return;
    const game = gameRef.current;
    if (game.history().length === 0) return;

    // Cancel any in-flight bot request.
    requestIdRef.current += 1;
    setThinking(false);
    setError(null);
    setResult(null);
    setPhase("playing");
    setSelected(null);
    flashTokenRef.current += 1;
    setFlashSquare(null);

    const humanTurn = humanColor === "white" ? "w" : "b";
    if (game.turn() !== humanTurn) {
      // Bot to move: undo only the human's last ply (and stop waiting).
      game.undo();
      setPlyCount(game.history().length);
      setFen(game.fen());
      return;
    }

    // Human to move: undo bot reply + human move when both exist.
    if (game.history().length >= 2) {
      game.undo();
      game.undo();
      setPlyCount(game.history().length);
      setFen(game.fen());
      return;
    }

    // Black: only the opening bot move remains — take it back and ask again.
    if (humanColor === "black" && game.history().length === 1) {
      game.undo();
      setPlyCount(0);
      setFen(game.fen());
      void requestBotMove(game, humanColor, mode, timeControl);
    }
  }, [humanColor, mode, paused, phase, requestBotMove, resigned, timeControl]);

  const tryHumanMove = useCallback(
    async (from: string, to: string) => {
      if (phase !== "playing" || thinking || resigned || paused) return false;
      const game = gameRef.current;
      const humanTurn = humanColor === "white" ? "w" : "b";
      if (game.turn() !== humanTurn) return false;

      let move;
      try {
        move = game.move({ from, to, promotion: "q" });
      } catch {
        signalIllegalMove(from, to);
        return false;
      }
      if (!move) {
        signalIllegalMove(from, to);
        return false;
      }

      applyHumanIncrement();
      syncFromGame(game, humanColor);
      if (game.isGameOver()) return true;
      await requestBotMove(game, humanColor, mode, timeControl);
      return true;
    },
    [
      applyHumanIncrement,
      humanColor,
      mode,
      paused,
      phase,
      requestBotMove,
      resigned,
      signalIllegalMove,
      syncFromGame,
      thinking,
      timeControl,
    ],
  );

  const onPieceDrop = useCallback(
    ({
      sourceSquare,
      targetSquare,
    }: {
      sourceSquare: string;
      targetSquare: string | null;
    }) => {
      if (
        !targetSquare ||
        phase !== "playing" ||
        thinking ||
        resigned ||
        paused
      ) {
        return false;
      }
      const game = gameRef.current;
      const humanTurn = humanColor === "white" ? "w" : "b";
      if (game.turn() !== humanTurn) return false;

      let move;
      try {
        move = game.move({
          from: sourceSquare,
          to: targetSquare,
          promotion: "q",
        });
      } catch {
        signalIllegalMove(sourceSquare, targetSquare);
        return false;
      }
      if (!move) {
        signalIllegalMove(sourceSquare, targetSquare);
        return false;
      }

      applyHumanIncrement();
      syncFromGame(game, humanColor);
      if (!game.isGameOver()) {
        void requestBotMove(game, humanColor, mode, timeControl);
      }
      return true;
    },
    [
      applyHumanIncrement,
      humanColor,
      mode,
      paused,
      phase,
      requestBotMove,
      resigned,
      signalIllegalMove,
      syncFromGame,
      thinking,
      timeControl,
    ],
  );

  const onSquareClick = useCallback(
    (square: string) => {
      if (phase !== "playing" || thinking || resigned || paused) return;
      const game = gameRef.current;
      const humanTurn = humanColor === "white" ? "w" : "b";
      if (game.turn() !== humanTurn) return;

      if (selected) {
        if (selected === square) {
          setSelected(null);
          return;
        }
        const targetPiece = game.get(square as Square);
        if (targetPiece && targetPiece.color === humanTurn) {
          setSelected(square);
          return;
        }
        void (async () => {
          const ok = await tryHumanMove(selected, square);
          if (!ok) {
            setSelected(null);
          }
        })();
        return;
      }

      const piece = game.get(square as Square);
      if (piece && piece.color === humanTurn) {
        setSelected(square);
      }
    },
    [humanColor, paused, phase, resigned, selected, thinking, tryHumanMove],
  );

  const setPausedAndMaybeResumeBot = useCallback(
    (nextPaused: boolean) => {
      if (phase !== "playing" || resigned || clockFlagged) return;
      if (nextPaused) {
        requestIdRef.current += 1;
        setThinking(false);
        setSelected(null);
        setPaused(true);
        return;
      }
      setPaused(false);
      const game = gameRef.current;
      if (game.isGameOver()) return;
      const humanTurn = humanColor === "white" ? "w" : "b";
      if (game.turn() !== humanTurn) {
        void requestBotMove(game, humanColor, mode, timeControl);
      }
    },
    [
      clockFlagged,
      humanColor,
      mode,
      phase,
      requestBotMove,
      resigned,
      timeControl,
    ],
  );

  const resign = useCallback(() => {
    if (phase !== "playing") return;
    requestIdRef.current += 1;
    setThinking(false);
    setPaused(false);
    setResigned(true);
    setPhase("ended");
    setResult(gameResultLabel(gameRef.current, humanColor, true));
    setSelected(null);
  }, [humanColor, phase]);

  const restart = useCallback(() => {
    requestIdRef.current += 1;
    gameRef.current = new Chess();
    setFen(gameRef.current.fen());
    setPhase("setup");
    setClockFlagged(null);
    setResult(null);
    setResigned(false);
    setPaused(false);
    setError(null);
    setThinking(false);
    setSelected(null);
    setCopyOk(false);
    setPlyCount(0);
  }, []);

  const copyPgn = useCallback(async () => {
    const game = gameRef.current;
    game.setHeader("Event", "SergeBot");
    game.setHeader("Site", "tahero4ek.ru");
    game.setHeader("White", humanColor === "white" ? "Player" : "SergeBot");
    game.setHeader("Black", humanColor === "black" ? "Player" : "SergeBot");
    if (resigned) {
      game.setHeader("Result", humanColor === "white" ? "0-1" : "1-0");
    } else if (game.isCheckmate()) {
      game.setHeader("Result", game.turn() === "w" ? "0-1" : "1-0");
    } else if (game.isDraw()) {
      game.setHeader("Result", "1/2-1/2");
    }
    const pgn = game.pgn();
    try {
      await navigator.clipboard.writeText(pgn);
      setCopyOk(true);
      window.setTimeout(() => setCopyOk(false), 2000);
    } catch {
      setError("Не удалось скопировать PGN.");
    }
  }, [humanColor, resigned]);

  const canInteract =
    phase === "playing" &&
    !thinking &&
    !resigned &&
    !paused;

  const canUndo =
    phase !== "setup" && !resigned && !paused && plyCount > 0;

  const boardOptions = useMemo(
    () => ({
      id: "sergebot-board",
      position: fen,
      boardOrientation: humanColor,
      allowDragging: canInteract,
      allowDrawingArrows: false,
      animationDurationInMs: 200,
      boardStyle: {
        width: "100%",
        height: "100%",
        overflow: "hidden",
      },
      // Coordinates sit on square edges and look clipped against the rounded frame.
      showNotation: false,
      // DragOverlay renders outside the board; without an explicit size the
      // piece SVG can blow up to the viewport (especially on touch swipe).
      draggingPieceStyle: {
        width: Math.round(squarePx * 0.9),
        height: Math.round(squarePx * 0.9),
        transform: "scale(1.04)",
      },
      lightSquareStyle: { backgroundColor: "#f0ede8" },
      darkSquareStyle: { backgroundColor: "#b7b0a4" },
      squareStyles: {
        ...(selected
          ? { [selected]: { backgroundColor: "rgba(10, 10, 10, 0.18)" } }
          : {}),
        ...(flashSquare
          ? { [flashSquare]: { backgroundColor: "rgba(220, 48, 48, 0.72)" } }
          : {}),
      },
      onPieceDrop,
      onSquareClick: ({ square }: { square: string }) => onSquareClick(square),
      canDragPiece: ({ piece }: { piece: { pieceType: string } }) => {
        if (!canInteract) return false;
        const isWhitePiece = piece.pieceType.startsWith("w");
        return humanColor === "white" ? isWhitePiece : !isWhitePiece;
      },
    }),
    [
      canInteract,
      fen,
      flashSquare,
      humanColor,
      onPieceDrop,
      onSquareClick,
      selected,
      squarePx,
    ],
  );

  if (loadingConfig) {
    return (
      <div className={styles.page}>
        <p className={styles.eyebrow}>SergeBot</p>
        <h1 className={styles.title}>Сыграй против меня</h1>
        <p className={styles.loading}>Загрузка…</p>
      </div>
    );
  }

  if (!config?.enabled) {
    return (
      <div className={styles.page}>
        <p className={styles.eyebrow}>SergeBot</p>
        <h1 className={styles.title}>Сыграй против меня</h1>
        <p className={styles.lead}>
          Модель на моих партиях Lichess (пуля / блиц / рапид) с часами и
          режимами стиля.
        </p>
        <div className={styles.disabledBox} role="status">
          <h2>Игра недоступна</h2>
          <p>
            {configError ||
              "SergeBot сейчас выключен. Зайдите позже — модель ещё готовится или временно отключена."}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div
      className={`${styles.page} ${phase !== "setup" ? styles.pageCompact : ""}`}
    >
      <div className={styles.layout}>
        <div className={styles.copyCol}>
          <p className={styles.eyebrow}>SergeBot</p>
          <h1 className={styles.title}>Сыграй против меня</h1>
          <p className={styles.lead}>
            Модель на моих партиях Lichess: пуля, блиц и рапид — с живыми часами
            и паузой.
          </p>
          <ul className={styles.bullets}>
            <li>
              Контроль времени меняет стиль: бот опирается на мои партии в том
              же TC.
            </li>
            <li>
              Stockfish даёт top-12 кандидатов; CatBoost выбирает «как я», не
              сильнейший ход engine.
            </li>
            <li>
              Режимы «в форме» / «в тильте» — аккуратнее или рискованнее поверх
              того же стиля.
            </li>
          </ul>

          <section className={styles.panel}>
            <h2 className={styles.panelTitle}>Настройки партии</h2>

            <div className={styles.field}>
              <p className={styles.fieldLabel}>Режим</p>
              <div className={styles.optionRow} role="group" aria-label="Режим">
                {modes.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={`${styles.option} ${mode === item.id ? styles.optionActive : ""}`}
                    onClick={() => setMode(item.id)}
                    disabled={phase === "playing"}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            </div>

            <div className={styles.field}>
              <p className={styles.fieldLabel}>Контроль времени</p>
              <div
                className={styles.tcGrid}
                role="radiogroup"
                aria-label="Контроль времени"
              >
                {timeControls.map((item) => {
                  const id = asTimeControlId(item.id);
                  const meta = TIME_CONTROL_META[id];
                  const active = timeControl === id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      role="radio"
                      aria-checked={active}
                      className={`${styles.tcCard} ${active ? styles.tcCardActive : ""}`}
                      onClick={() => setTimeControl(id)}
                      disabled={phase === "playing"}
                    >
                      <span className={styles.tcName}>{item.label}</span>
                      <span className={styles.tcClock}>{meta.clock}</span>
                      <span className={styles.tcHint}>{meta.hint}</span>
                    </button>
                  );
                })}
              </div>
              <p className={styles.fieldHint}>
                Стиль модели + часы на доске. Сначала мои партии в этом TC.
              </p>
            </div>

            <div className={styles.field}>
              <p className={styles.fieldLabel}>Цвет</p>
              <div className={styles.optionRow} role="group" aria-label="Цвет">
                {(
                  [
                    ["white", "Белые"],
                    ["black", "Черные"],
                    ["random", "Случайно"],
                  ] as const
                ).map(([value, label]) => (
                  <button
                    key={value}
                    type="button"
                    className={`${styles.option} ${colorChoice === value ? styles.optionActive : ""}`}
                    onClick={() => setColorChoice(value)}
                    disabled={phase === "playing"}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            <div className={styles.actions}>
              {phase === "setup" ? (
                <button
                  type="button"
                  className={styles.btnPrimary}
                  onClick={() => void startGame()}
                >
                  Начать партию
                </button>
              ) : null}
            {phase === "playing" ? (
              <>
                <button
                  type="button"
                  className={styles.btnGhost}
                  onClick={() => setPausedAndMaybeResumeBot(!paused)}
                >
                  {paused ? "Продолжить" : "Пауза"}
                </button>
                <button
                  type="button"
                  className={styles.btnGhost}
                  onClick={resign}
                  disabled={thinking && !paused}
                >
                  Сдаться
                </button>
              </>
            ) : null}
            {phase !== "setup" ? (
              <>
                <button
                  type="button"
                  className={styles.btnGhost}
                  onClick={undoMove}
                  disabled={!canUndo}
                >
                  Отменить ход
                </button>
                <button
                  type="button"
                  className={styles.btnGhost}
                  onClick={restart}
                >
                  Заново
                </button>
                <button
                  type="button"
                  className={styles.btnGhost}
                  onClick={() => void copyPgn()}
                >
                  Копировать PGN
                </button>
              </>
            ) : null}
            </div>

            {copyOk ? <p className={styles.copyOk}>PGN скопирован</p> : null}

            {paused && phase === "playing" ? (
              <div className={`${styles.statusBox} ${styles.statusThinking}`}>
                Пауза — ваши часы остановлены
              </div>
            ) : null}
            {thinking && !paused ? (
              <div className={`${styles.statusBox} ${styles.statusThinking}`}>
                SergeBot думает…
              </div>
            ) : null}
            {error ? (
              <div
                className={`${styles.statusBox} ${styles.statusError}`}
                role="alert"
              >
                {error}
              </div>
            ) : null}
            {result ? (
              <div className={`${styles.statusBox} ${styles.statusResult}`}>
                {result}
              </div>
            ) : null}
          </section>
        </div>

        <section className={styles.boardCol}>
          {(() => {
            const humanMs =
              humanColor === "white" ? whiteClockMs : blackClockMs;
            const activeTurn = fen.split(" ")[1] === "b" ? "black" : "white";
            const clocksLive = phase === "playing" || phase === "ended";
            const clockTicking =
              clocksLive &&
              !paused &&
              phase === "playing" &&
              activeTurn === humanColor;
            return (
              <>
                <div className={styles.boardWrap} ref={boardWrapRef}>
                  {useFallbackBoard ? (
                    <FallbackBoard
                      fen={fen}
                      orientation={humanColor}
                      interactive={canInteract}
                      selected={selected}
                      flashSquare={flashSquare}
                      onSquareClick={onSquareClick}
                    />
                  ) : (
                    <ChessboardBoundary
                      onError={() => setUseFallbackBoard(true)}
                    >
                      <Chessboard options={boardOptions} />
                    </ChessboardBoundary>
                  )}
                  {paused ? (
                    <div
                      className={`${styles.boardOverlay} ${styles.boardOverlayPaused}`}
                      aria-hidden
                    >
                      <span className={styles.thinkingPill}>Пауза</span>
                    </div>
                  ) : null}
                  {thinking && !paused ? (
                    <div className={styles.boardOverlay} aria-hidden>
                      <span className={styles.thinkingPill}>
                        <span className={styles.dot} />
                        Думает…
                      </span>
                    </div>
                  ) : null}
                </div>
                {clocksLive ? (
                  <div
                    className={`${styles.clockBar} ${
                      clockTicking ? styles.clockBarActive : ""
                    } ${paused ? styles.clockBarPaused : ""} ${
                      humanMs <= 20_000 ? styles.clockBarLow : ""
                    }`}
                    aria-label="Ваши часы"
                  >
                    <span className={styles.clockLabel}>Вы</span>
                    <span className={styles.clockTime}>
                      {formatClock(humanMs)}
                    </span>
                  </div>
                ) : null}
              </>
            );
          })()}
          <div className={styles.metaRow}>
            {phase === "playing" || phase === "ended" ? (
              <>
                <span className={styles.metaChip}>
                  Вы: {humanColor === "white" ? "белые" : "чёрные"}
                </span>
                <span className={styles.metaChip}>
                  {modes.find((m) => m.id === mode)?.label || mode}
                </span>
                <span className={styles.metaChip}>
                  {timeControls.find((t) => t.id === timeControl)?.label ||
                    timeControl}{" "}
                  · {TIME_CONTROL_META[timeControl].clock}
                </span>
              </>
            ) : (
              <span>Выберите настройки и нажмите «Начать партию»</span>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
