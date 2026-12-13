import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { ChecklistEpisodePack } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { FONT_SANS } from './SharedPrimitives';

const ThumbInner: React.FC<{ ep: ChecklistEpisodePack }> = ({ ep }) => {
  const theme = useEditorialTheme();
  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, padding: '72px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 30 }}>
      <div style={{ display: 'flex', gap: 20 }}>
        <span style={{ padding: '12px 26px', borderRadius: 999, backgroundColor: theme.accent, color: theme.onAccent, fontSize: 32, fontWeight: 900 }}>
          STEP {ep.episodeNumber} OF {ep.totalSteps}
        </span>
        <span style={{ padding: '12px 26px', borderRadius: 999, backgroundColor: theme.secondarySoft, color: theme.secondaryAccent, fontSize: 32, fontWeight: 900 }}>
          {ep.deadline}
        </span>
      </div>
      <div style={{ fontSize: 78, fontWeight: 900, color: theme.ink, lineHeight: 1.08 }}>{ep.title}</div>
      <div style={{ fontSize: 36, fontWeight: 600, color: theme.inkSecondary }}>{ep.seriesTitle}</div>
    </AbsoluteFill>
  );
};

export const ChecklistThumbnail: React.FC<ChecklistEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'light'} episodeNumber={props.episodeNumber}>
    <ThumbInner ep={props} />
  </EditorialThemeProvider>
);
