import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { ExamDrillEpisodePack } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { FONT_SANS } from './SharedPrimitives';

const ThumbInner: React.FC<{ ep: ExamDrillEpisodePack }> = ({ ep }) => {
  const theme = useEditorialTheme();
  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, padding: '72px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 30 }}>
      <div style={{ display: 'flex', gap: 20 }}>
        <span style={{ padding: '12px 28px', borderRadius: 999, backgroundColor: theme.accent, color: theme.onAccent, fontSize: 32, fontWeight: 900 }}>
          {ep.thumbnailBadge}
        </span>
        <span style={{ padding: '12px 28px', borderRadius: 999, backgroundColor: theme.secondarySoft, color: theme.secondaryAccent, fontSize: 32, fontWeight: 900 }}>
          EP {String(ep.episodeNumber).padStart(2, '0')}
        </span>
      </div>
      <div style={{ fontSize: 76, fontWeight: 900, color: theme.ink, lineHeight: 1.08 }}>{ep.title}</div>
      <div style={{ fontSize: 36, fontWeight: 700, color: theme.inkSecondary }}>{ep.examTip}</div>
    </AbsoluteFill>
  );
};

export const ExamDrillThumbnail: React.FC<ExamDrillEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'light'} episodeNumber={props.episodeNumber}>
    <ThumbInner ep={props} />
  </EditorialThemeProvider>
);
