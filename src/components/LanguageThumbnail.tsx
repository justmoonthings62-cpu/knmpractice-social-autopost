import React from 'react';
import { AbsoluteFill } from 'remotion';
import type { LanguageEpisodePack } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { FONT_SANS } from './SharedPrimitives';

const ThumbInner: React.FC<{ ep: LanguageEpisodePack }> = ({ ep }) => {
  const theme = useEditorialTheme();
  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, flexDirection: 'row', display: 'flex' }}>
      <div style={{ flex: 1.15, padding: '72px 64px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28 }}>
        <div style={{ display: 'inline-flex', alignSelf: 'flex-start', padding: '12px 26px', borderRadius: 999, backgroundColor: theme.accent, color: theme.onAccent, fontSize: 30, fontWeight: 900 }}>
          EP {String(ep.episodeNumber).padStart(2, '0')} · {ep.thumbnailBadge}
        </div>
        <div style={{ fontSize: 74, fontWeight: 900, color: theme.ink, lineHeight: 1.08 }}>{ep.title}</div>
        <div style={{ fontSize: 34, fontWeight: 600, color: theme.inkSecondary }}>{ep.moduleName}</div>
      </div>

      <div style={{ flex: 0.85, backgroundColor: theme.darkPanel, padding: '72px 56px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28 }}>
        {(ep.thumbnailPreviewTarget || []).slice(0, 2).map((line, i) => (
          <div key={i} style={{ padding: '32px 36px', borderRadius: 26, backgroundColor: 'rgba(255,255,255,0.08)', border: '2px solid rgba(255,255,255,0.16)', fontSize: 44, fontWeight: 800, color: theme.darkPanelInk }}>
            “{line}”
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

export const LanguageThumbnail: React.FC<LanguageEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'light'} episodeNumber={props.episodeNumber}>
    <ThumbInner ep={props} />
  </EditorialThemeProvider>
);
