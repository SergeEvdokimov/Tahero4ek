import { getVerifiedStaffOrNull } from "@/lib/staff";
import { SiteHeader } from "./SiteHeader";

type AppHeaderProps = {
  active?:
    | "home"
    | "experience"
    | "chess"
    | "projects"
    | "security"
    | "hacked"
    | "architecture";
};

export async function AppHeader({ active }: AppHeaderProps) {
  const staff = await getVerifiedStaffOrNull();
  return <SiteHeader active={active} showAdmin={Boolean(staff)} />;
}
