type Props = { size?: number; strokeWidth?: number }

const icon = (d: string) => function Icon({ size = 24, strokeWidth = 2 }: Props) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
}

export const ArrowDown = icon('M12 5v14M5 12l7 7 7-7')
export const ArrowLeft = icon('M19 12H5M12 5l-7 7 7 7')
export const ArrowRight = icon('M5 12h14M12 5l7 7-7 7')
export const ArrowUpRight = icon('M7 17 17 7M7 7h10v10')
export const Check = icon('M20 6 9 17l-5-5')
export const ChevronDown = icon('M6 9l6 6 6-6')
export const HeartPulse = icon('M12 21S3 15 3 8.5A4.5 4.5 0 0 1 12 6a4.5 4.5 0 0 1 9 2.5C21 15 12 21 12 21ZM4 12h5l2-3 2 6 2-3h5')
export const LockKeyhole = icon('M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4')
export const MessageCircle = icon('M21 12a9 9 0 0 1-13 8l-5 1 1-5a9 9 0 1 1 17-4Z')
export const Phone = icon('M5 4h4l2 5-3 2a12 12 0 0 0 5 5l2-3 5 2v4c0 1-1 2-2 2A17 17 0 0 1 3 6c0-1 1-2 2-2Z')
export const ShieldCheck = icon('M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6ZM9 12l2 2 4-4')
export const Siren = icon('M7 18v-6a5 5 0 0 1 10 0v6M5 21h14M12 2v2M3 6l2 1M21 6l-2 1')
export const Wind = icon('M3 8h11a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h6a2.5 2.5 0 1 1-2.5 2.5')
export const X = icon('M18 6 6 18M6 6l12 12')
