export function BrokenQueenIllustration({
  className,
}: {
  className?: string;
}) {
  return (
    <svg
      className={className}
      viewBox="0 0 320 360"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden
    >
      {/* Dashed “wrong route” path like in the template */}
      <path
        d="M52 250c28-42 46-70 58-98 10-24 8-48-8-66-14-16-36-18-52-6"
        stroke="#d6d6d6"
        strokeWidth="2"
        strokeDasharray="5 8"
        strokeLinecap="round"
      />
      <path
        d="M214 92c34 18 56 48 62 86 6 36-6 72-34 98"
        stroke="#d6d6d6"
        strokeWidth="2"
        strokeDasharray="5 8"
        strokeLinecap="round"
      />
      <path
        d="M252 286l10 10M252 296l10-10"
        stroke="#c0c0c0"
        strokeWidth="2.2"
        strokeLinecap="round"
      />

      {/* Whole piece slightly tilted */}
      <g transform="rotate(-9 160 200)">
        {/* Top half — crown + collar, lifted up */}
        <g transform="translate(0 -10)">
          <circle cx="160" cy="58" r="7" stroke="#111" strokeWidth="2.2" />
          <path
            d="M160 65v18"
            stroke="#111"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          <path
            d="M128 92
               C132 78 148 72 160 72
               C172 72 188 78 192 92
               L184 108
               C176 118 168 122 160 122
               C152 122 144 118 136 108
               Z"
            stroke="#111"
            strokeWidth="2.2"
            strokeLinejoin="round"
          />
          <path
            d="M136 108c8 8 16 12 24 12s16-4 24-12"
            stroke="#111"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
          {/* Jagged bottom edge of top half */}
          <path
            d="M136 122
               L144 130
               L152 118
               L160 134
               L168 120
               L176 132
               L184 122"
            stroke="#111"
            strokeWidth="2"
            strokeLinejoin="round"
            strokeLinecap="round"
          />
        </g>

        {/* Shatter / impact rays at the break */}
        <g stroke="#111" strokeWidth="1.7" strokeLinecap="round">
          <path d="M160 148v-12" />
          <path d="M146 150l-10-10" />
          <path d="M174 150l10-10" />
          <path d="M138 162l-14-2" />
          <path d="M182 162l14-2" />
          <path d="M144 174l-10 8" />
          <path d="M176 174l10 8" />
        </g>
        <g stroke="#c8c8c8" strokeWidth="1.4" strokeLinecap="round">
          <path d="M152 156l-6-8" />
          <path d="M168 156l6-8" />
          <path d="M150 170l-8 4" />
          <path d="M170 170l8 4" />
        </g>

        {/* Bottom half — body + base, shifted down a bit */}
        <g transform="translate(0 12)">
          {/* Jagged top edge of bottom half */}
          <path
            d="M136 168
               L144 160
               L152 172
               L160 156
               L168 170
               L176 158
               L184 168"
            stroke="#111"
            strokeWidth="2"
            strokeLinejoin="round"
            strokeLinecap="round"
          />
          <path
            d="M140 168
               C136 188 132 210 134 232
               C136 248 144 258 160 258
               C176 258 184 248 186 232
               C188 210 184 188 180 168"
            stroke="#111"
            strokeWidth="2.2"
            strokeLinejoin="round"
          />
          <path
            d="M134 236c8 6 16 8 26 8s18-2 26-8"
            stroke="#111"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
          <path
            d="M118 268
               C128 258 144 254 160 254
               C176 254 192 258 202 268
               L202 282
               L118 282
               Z"
            stroke="#111"
            strokeWidth="2.2"
            strokeLinejoin="round"
          />
          <rect
            x="108"
            y="282"
            width="104"
            height="18"
            rx="3"
            stroke="#111"
            strokeWidth="2.2"
          />
        </g>
      </g>
    </svg>
  );
}
