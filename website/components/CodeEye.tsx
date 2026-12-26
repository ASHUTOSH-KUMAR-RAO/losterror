/** The logo: < > brackets with an orange block. */
export function CodeEye({ className, color = "#FFA8C5", block = "#FF6A3D", width = 10, view = "0 0 96 64" }: {
  className?: string;
  color?: string;
  block?: string;
  width?: number;
  view?: string;
}) {
  return (
    <svg viewBox={view} className={className} aria-hidden="true">
      <path d="M40 7L11 32L40 57M56 7L85 32L56 57" fill="none" stroke={color} strokeWidth={width} />
      <rect x="37" y="21" width="22" height="22" fill={block} />
    </svg>
  );
}
