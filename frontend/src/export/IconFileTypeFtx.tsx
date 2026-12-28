/** Fencing Time's file type, drawn after Tabler's `IconFileTypePdf`, whose set
 *  has none for it: the same page with the letters FTX under it. */
export default function IconFileTypeFtx({ size, stroke }: { size: number; stroke: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={stroke}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M14 3v4a1 1 0 0 0 1 1h4" />
      <path d="M5 12v-7a2 2 0 0 1 2 -2h7l5 5v4" />
      <path d="M5 21v-6h3" />
      <path d="M5 18h2.5" />
      <path d="M10.5 15h4" />
      <path d="M12.5 15v6" />
      <path d="M17 15l3 6" />
      <path d="M20 15l-3 6" />
    </svg>
  );
}
