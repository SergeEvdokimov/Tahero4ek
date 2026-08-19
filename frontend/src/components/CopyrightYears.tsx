"use client";

import { useEffect, useState } from "react";

const COPYRIGHT_START = 2025;

function formatCopyrightYears(now: Date): string {
  const year = now.getFullYear();
  if (year <= COPYRIGHT_START) {
    return String(COPYRIGHT_START);
  }
  return `${COPYRIGHT_START}–${year}`;
}

export function CopyrightYears() {
  const [years, setYears] = useState(String(COPYRIGHT_START));

  useEffect(() => {
    setYears(formatCopyrightYears(new Date()));
  }, []);

  return <span suppressHydrationWarning>{years}</span>;
}
