import { redirect } from "next/navigation";
import { requireVerifiedStaff } from "@/lib/staff";

export const metadata = {
  title: "Import Lichess game — Dev",
  robots: { index: false, follow: false },
};

export default async function LegacyLichessImportPage() {
  await requireVerifiedStaff();
  redirect("/chess/add");
}
