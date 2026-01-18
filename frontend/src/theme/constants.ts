/**
 * Centralized theme constants for consistent styling across the application
 */

// Status color mappings for badges, icons, and backgrounds
export const STATUS_COLORS = {
  online: {
    badge: 'badge-success',
    icon: 'text-success',
    bg: 'bg-success/10',
    border: 'border-success/30',
    text: 'text-success',
  },
  offline: {
    badge: 'badge-danger',
    icon: 'text-danger',
    bg: 'bg-danger/10',
    border: 'border-danger/30',
    text: 'text-danger',
  },
  warning: {
    badge: 'badge-warning',
    icon: 'text-warning',
    bg: 'bg-warning/10',
    border: 'border-warning/30',
    text: 'text-warning',
  },
  error: {
    badge: 'badge-danger',
    icon: 'text-danger',
    bg: 'bg-danger/10',
    border: 'border-danger/30',
    text: 'text-danger',
  },
  rebooting: {
    badge: 'badge-info',
    icon: 'text-info',
    bg: 'bg-info/10',
    border: 'border-info/30',
    text: 'text-info',
  },
  updating: {
    badge: 'badge-purple',
    icon: 'text-purple-400',
    bg: 'bg-purple-500/10',
    border: 'border-purple-500/30',
    text: 'text-purple-400',
  },
  pending: {
    badge: 'badge-info',
    icon: 'text-info',
    bg: 'bg-info/10',
    border: 'border-info/30',
    text: 'text-info',
  },
} as const

// Chart color palette for consistent data visualization
export const CHART_COLORS = {
  primary: '#22c55e',      // Green - main hashrate
  secondary: '#3b82f6',    // Blue - secondary metrics
  tertiary: '#8b5cf6',     // Purple - tertiary data
  quaternary: '#f59e0b',   // Amber - fourth data series
  success: '#22c55e',
  warning: '#eab308',
  danger: '#ef4444',
  info: '#3b82f6',
  // For multi-series charts
  series: [
    '#22c55e', // Green
    '#3b82f6', // Blue
    '#8b5cf6', // Purple
    '#f59e0b', // Amber
    '#ec4899', // Pink
    '#06b6d4', // Cyan
    '#f97316', // Orange
    '#84cc16', // Lime
  ],
} as const

// Chart tooltip styling configuration
export const CHART_TOOLTIP_STYLE = {
  contentStyle: {
    backgroundColor: 'rgba(28, 28, 30, 0.95)',
    border: '1px solid rgba(255,255,255,0.12)',
    borderRadius: '8px',
    backdropFilter: 'blur(20px)',
    boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4), inset 0 1px 1px rgba(255, 255, 255, 0.1)',
  },
  labelStyle: { color: 'rgba(255,255,255,0.7)' },
  itemStyle: { color: '#fff' },
} as const

// Alert severity colors
export const ALERT_SEVERITY_COLORS = {
  critical: {
    bg: 'bg-danger/10',
    border: 'border-danger/30',
    text: 'text-danger',
    icon: 'text-danger',
  },
  warning: {
    bg: 'bg-warning/10',
    border: 'border-warning/30',
    text: 'text-warning',
    icon: 'text-warning',
  },
  info: {
    bg: 'bg-info/10',
    border: 'border-info/30',
    text: 'text-info',
    icon: 'text-info',
  },
  low: {
    bg: 'bg-success/10',
    border: 'border-success/30',
    text: 'text-success',
    icon: 'text-success',
  },
} as const

// Temperature thresholds and colors
export const TEMP_THRESHOLDS = {
  normal: { max: 70, color: 'text-success', bg: 'bg-success/10' },
  warm: { max: 80, color: 'text-warning', bg: 'bg-warning/10' },
  hot: { max: 90, color: 'text-danger-light', bg: 'bg-danger/10' },
  critical: { max: Infinity, color: 'text-danger', bg: 'bg-danger/20' },
} as const

// Helper function to get temperature color
export function getTempColor(temp: number): { color: string; bg: string } {
  if (temp <= TEMP_THRESHOLDS.normal.max) return TEMP_THRESHOLDS.normal
  if (temp <= TEMP_THRESHOLDS.warm.max) return TEMP_THRESHOLDS.warm
  if (temp <= TEMP_THRESHOLDS.hot.max) return TEMP_THRESHOLDS.hot
  return TEMP_THRESHOLDS.critical
}

// Hashrate efficiency thresholds
export const EFFICIENCY_THRESHOLDS = {
  excellent: { min: 95, color: 'text-success', label: 'Excellent' },
  good: { min: 85, color: 'text-info', label: 'Good' },
  fair: { min: 70, color: 'text-warning', label: 'Fair' },
  poor: { min: 0, color: 'text-danger', label: 'Poor' },
} as const

// Helper function to get efficiency color
export function getEfficiencyColor(percent: number): { color: string; label: string } {
  if (percent >= EFFICIENCY_THRESHOLDS.excellent.min) return EFFICIENCY_THRESHOLDS.excellent
  if (percent >= EFFICIENCY_THRESHOLDS.good.min) return EFFICIENCY_THRESHOLDS.good
  if (percent >= EFFICIENCY_THRESHOLDS.fair.min) return EFFICIENCY_THRESHOLDS.fair
  return EFFICIENCY_THRESHOLDS.poor
}

// Breakpoints matching Tailwind config
export const BREAKPOINTS = {
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  '2xl': 1536,
} as const

// Animation durations
export const ANIMATION_DURATION = {
  fast: 150,
  base: 200,
  slow: 300,
  slower: 500,
} as const

// Glass effect preset combinations for each component type
export const GLASS_EFFECTS = {
  // Maximum depth for modals/dialogs
  dialog: 'glass-deep glass-shimmer',
  // Heavy frost for cards
  card: 'glass-frost glass-shine',
  // Interactive cards with hover
  cardInteractive: 'glass-frost glass-hover-glow',
  // Layered nested components
  nested: 'glass-layered',
  // Inset stat boxes
  stat: 'glass-inset',
  // Status-colored variants
  accent: {
    blue: 'glass-accent-blue',
    green: 'glass-accent-green',
    orange: 'glass-accent-orange',
    red: 'glass-accent-red',
  },
  // Shimmer animation for important elements
  shimmer: 'glass-shimmer',
  // Glow on hover
  hover: 'glass-hover-glow',
  // Gradient divider
  divider: 'glass-divider',
} as const

// Type exports for type safety
export type StatusType = keyof typeof STATUS_COLORS
export type AlertSeverity = keyof typeof ALERT_SEVERITY_COLORS
export type Breakpoint = keyof typeof BREAKPOINTS
export type GlassAccent = keyof typeof GLASS_EFFECTS.accent
