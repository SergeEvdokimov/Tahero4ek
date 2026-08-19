export function KnightIllustration({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="0 0 320 360"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden
    >
      <path
        d="M58 286c36-18 58-52 58-92 0-34-14-64-38-86"
        stroke="#d8d8d8"
        strokeWidth="2"
        strokeDasharray="6 8"
        strokeLinecap="round"
      />
      <path
        d="M116 108c18-8 34-8 48 2 16 12 24 30 22 52-2 24-16 44-36 58"
        stroke="#111"
        strokeWidth="2.2"
        strokeLinejoin="round"
      />
      <path
        d="M150 58c8-18 24-28 42-24 18 4 28 18 26 36-2 14-12 24-24 28"
        stroke="#111"
        strokeWidth="2.2"
        strokeLinejoin="round"
      />
      <path
        d="M132 120c-10 18-14 38-12 58 2 22 12 42 28 56 10 8 18 18 22 30"
        stroke="#111"
        strokeWidth="2.2"
        strokeLinejoin="round"
      />
      <path
        d="M118 234c-8 28-2 52 18 68 14 12 32 16 50 10"
        stroke="#111"
        strokeWidth="2.2"
        strokeLinejoin="round"
      />
      <rect
        x="72"
        y="286"
        width="176"
        height="18"
        rx="4"
        stroke="#111"
        strokeWidth="2.2"
      />
      <path
        d="M248 210c14 18 24 42 26 68"
        stroke="#d8d8d8"
        strokeWidth="2"
        strokeDasharray="6 8"
        strokeLinecap="round"
      />
      <path
        d="M274 278l10 10M274 288l10-10"
        stroke="#bdbdbd"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
    </svg>
  );
}
