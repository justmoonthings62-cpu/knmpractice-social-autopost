import React, { createContext, useContext } from 'react';

export type ThemeMode = 'light' | 'dark';
export type GrammarRole =
  | 'SUBJECT'
  | 'VERB'
  | 'MODE'
  | 'OBJECT'
  | 'TIME'
  | 'PLACE'
  | 'QUESTION';

export interface RoleBadgePalette {
  readonly bg: string;
  readonly border: string;
  readonly text: string;
}

export interface EditorialTheme {
  readonly mode: ThemeMode;
  readonly canvas: string;
  readonly cardElevated: string;
  readonly cardSubtle: string;
  readonly darkPanel: string;
  readonly darkPanelInk: string;
  readonly ink: string;
  readonly inkSecondary: string;
  readonly inkMuted: string;
  readonly onAccent: string;
  readonly border: string;
  readonly accent: string;
  readonly accentSoft: string;
  readonly secondaryAccent: string;
  readonly secondarySoft: string;
  readonly success: string;
  readonly successSoft: string;
  readonly roleColors: Record<GrammarRole, RoleBadgePalette>;
}

const MODULE_PALETTES = [
  { accent: '#4F46E5', soft: 'rgba(79,70,229,0.12)', sec: '#EA580C', secSoft: 'rgba(234,88,12,0.12)' },
  { accent: '#0284C7', soft: 'rgba(2,132,199,0.12)', sec: '#0D9488', secSoft: 'rgba(13,148,136,0.12)' },
  { accent: '#059669', soft: 'rgba(5,150,105,0.12)', sec: '#4F46E5', secSoft: 'rgba(79,70,229,0.12)' },
  { accent: '#7C3AED', soft: 'rgba(124,58,237,0.12)', sec: '#DB2777', secSoft: 'rgba(219,39,119,0.12)' },
  { accent: '#EA580C', soft: 'rgba(234,88,12,0.12)', sec: '#2563EB', secSoft: 'rgba(37,99,235,0.12)' },
] as const;

const ROLE_COLORS_LIGHT: Record<GrammarRole, RoleBadgePalette> = {
  SUBJECT: { bg: '#EEF2FF', border: '#A5B4FC', text: '#3730A3' },
  VERB: { bg: '#FFF7ED', border: '#FDBA74', text: '#C2410C' },
  MODE: { bg: '#ECFDF5', border: '#6EE7B7', text: '#047857' },
  OBJECT: { bg: '#F0F9FF', border: '#7DD3FC', text: '#0369A1' },
  TIME: { bg: '#FAF5FF', border: '#D8B4FE', text: '#7E22CE' },
  PLACE: { bg: '#FEFCE8', border: '#FDE047', text: '#A16207' },
  QUESTION: { bg: '#FDF2F8', border: '#F9A8D4', text: '#BE185D' },
};

const ROLE_COLORS_DARK: Record<GrammarRole, RoleBadgePalette> = {
  SUBJECT: { bg: 'rgba(99,102,241,0.22)', border: '#818CF8', text: '#E0E7FF' },
  VERB: { bg: 'rgba(249,115,22,0.22)', border: '#FB923C', text: '#FFEDD5' },
  MODE: { bg: 'rgba(16,185,129,0.22)', border: '#34D399', text: '#D1FAE5' },
  OBJECT: { bg: 'rgba(14,165,233,0.22)', border: '#38BDF8', text: '#E0F2FE' },
  TIME: { bg: 'rgba(168,85,247,0.22)', border: '#C084FC', text: '#F3E8FF' },
  PLACE: { bg: 'rgba(234,179,8,0.22)', border: '#FACC15', text: '#FEF9C3' },
  QUESTION: { bg: 'rgba(236,72,153,0.22)', border: '#F472B6', text: '#FCE7F3' },
};

export function buildEditorialTheme(mode: ThemeMode = 'light', episodeNumber = 1): EditorialTheme {
  const idx = Math.floor(Math.max(0, episodeNumber - 1) / 10) % MODULE_PALETTES.length;
  const pal = MODULE_PALETTES[idx];

  if (mode === 'dark') {
    return {
      mode: 'dark',
      canvas: '#0F172A',
      cardElevated: '#1E293B',
      cardSubtle: '#172033',
      darkPanel: '#090E1A',
      darkPanelInk: '#F8FAFC',
      ink: '#F8FAFC',
      inkSecondary: '#CBD5E1',
      inkMuted: '#94A3B8',
      onAccent: '#FFFFFF',
      border: 'rgba(226,232,240,0.14)',
      accent: '#38BDF8',
      accentSoft: 'rgba(56,189,248,0.16)',
      secondaryAccent: '#FB923C',
      secondarySoft: 'rgba(251,146,60,0.16)',
      success: '#34D399',
      successSoft: 'rgba(52,211,153,0.16)',
      roleColors: ROLE_COLORS_DARK,
    };
  }

  return {
    mode: 'light',
    canvas: '#FAF7F2',
    cardElevated: '#FFFFFF',
    cardSubtle: '#F1F5F9',
    darkPanel: '#0F172A',
    darkPanelInk: '#F8FAFC',
    ink: '#0F172A',
    inkSecondary: '#334155',
    inkMuted: '#64748B',
    onAccent: '#FFFFFF',
    border: '#CBD5E1',
    accent: pal.accent,
    accentSoft: pal.soft,
    secondaryAccent: pal.sec,
    secondarySoft: pal.secSoft,
    success: '#059669',
    successSoft: 'rgba(5,150,105,0.12)',
    roleColors: ROLE_COLORS_LIGHT,
  };
}

const ThemeContext = createContext<EditorialTheme>(buildEditorialTheme('light', 1));

export const EditorialThemeProvider: React.FC<{
  mode?: ThemeMode;
  episodeNumber?: number;
  children: React.ReactNode;
}> = ({ mode = 'light', episodeNumber = 1, children }) => (
  <ThemeContext.Provider value={buildEditorialTheme(mode, episodeNumber)}>
    {children}
  </ThemeContext.Provider>
);

export const useEditorialTheme = (): EditorialTheme => useContext(ThemeContext);
