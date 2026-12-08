import { SiteShell } from "@/components/SiteShell";
import { SergeBotPlay } from "./SergeBotPlay";

export const metadata = {
  alternates: { canonical: "/chess/play" },
  title: "Сыграй против меня — Serge Evdokimov",
  description:
    "SergeBot: персональная модель на пуле, блице и рапиде — часы, пауза, режимы стиля",
};

export default function ChessPlayPage() {
  return (
    <SiteShell active="chess">
      <SergeBotPlay />
    </SiteShell>
  );
}
