const COPYRIGHT_START = 2025;

function formatCopyrightYears(now: Date): string {
  const year = now.getFullYear();
  if (year <= COPYRIGHT_START) {
    return String(COPYRIGHT_START);
  }
  return `${COPYRIGHT_START}–${year}`;
}

export function CopyrightYears() {
  return <span>{formatCopyrightYears(new Date())}</span>;
}
