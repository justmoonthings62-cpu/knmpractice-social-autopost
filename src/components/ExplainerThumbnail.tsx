import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { ExplainerEpisodePack } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { FONT_SANS } from './SharedPrimitives';

const ThumbInner: React.FC<{ ep: ExplainerEpisodePack }> = ({ ep }) => {
  const theme = useEditorialTheme();
  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, padding: '72px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 30 }}>
      <div style={{ display: 'inline-flex', alignSelf: 'flex-start', padding: '12px 26px', borderRadius: 999, backgroundColor: theme.accent, color: theme.onAccent, fontSize: 30, fontWeight: 900 }}>
        {ep.thumbnailBadge} · {ep.moduleName}
      </div>
      <div style={{ fontSize: 78, fontWeight: 900, color: theme.ink, lineHeight: 1.08 }}>{ep.title}</div>
      <div style={{ display: 'inline-flex', alignSelf: 'flex-start', padding: '16px 32px', borderRadius: 20, backgroundColor: theme.cardElevated, border: `2px solid ${theme.accent}`, fontSize: 36, fontWeight: 800, color: theme.accent }}>
        {ep.hookStat}
      </div>
    </AbsoluteFill>
  );
};

export const ExplainerThumbnail: React.FC<ExplainerEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'dark'} episodeNumber={props.episodeNumber}>
    <ThumbInner ep={props} />
  </EditorialThemeProvider>
);
