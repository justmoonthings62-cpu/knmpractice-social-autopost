import React from 'react';
import { AbsoluteFill } from 'remotion';
import type {
  ChecklistEpisodePack,
  ExamDrillEpisodePack,
  ExplainerEpisodePack,
  LanguageEpisodePack,
} from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { FONT_SANS } from './SharedPrimitives';

export type AnyEpisodePack =
  | LanguageEpisodePack
  | ChecklistEpisodePack
  | ExplainerEpisodePack
  | ExamDrillEpisodePack;

function extractHighlights(ep: AnyEpisodePack): string[] {
  if (ep.template === 'language_course') {
    return ep.phrases.slice(0, 3).map((p) => `${p.targetText} — ${p.sourceText}`);
  }
  if (ep.template === 'checklist_guide') {
    return ep.requirements.slice(0, 3).map((r) => `${r.title}: ${r.detail}`);
  }
  if (ep.template === 'exam_drill') {
    return ep.drills.slice(0, 3).map((d) => `${d.label}: ${d.reusableFrame}`);
  }
  return ep.concepts.slice(0, 3).map((c) => `${c.title} — ${c.highlight}`);
}

const ShareCardInner: React.FC<{ ep: AnyEpisodePack }> = ({ ep }) => {
  const theme = useEditorialTheme();
  const highlights = extractHighlights(ep);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: theme.canvas,
        fontFamily: FONT_SANS,
        padding: '44px 52px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span
          style={{
            padding: '8px 20px',
            borderRadius: 999,
            backgroundColor: theme.accent,
            color: theme.onAccent,
            fontSize: 22,
            fontWeight: 900,
          }}
        >
          {ep.seriesTitle} · EP {String(ep.episodeNumber).padStart(2, '0')}
        </span>
        <span style={{ fontSize: 22, fontWeight: 700, color: theme.inkMuted }}>
          1080p Video + Interactive Guide
        </span>
      </div>

      <div>
        <div style={{ fontSize: 46, fontWeight: 900, color: theme.ink, lineHeight: 1.12 }}>
          {ep.title}
        </div>
        <div style={{ fontSize: 24, color: theme.inkSecondary, marginTop: 10 }}>{ep.subtitle}</div>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        {highlights.map((line, i) => (
          <div
            key={i}
            style={{
              padding: '14px 20px',
              borderRadius: 14,
              backgroundColor: theme.cardElevated,
              border: `2px solid ${theme.border}`,
              fontSize: 22,
              fontWeight: 700,
              color: theme.ink,
              whiteSpace: 'nowrap',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
            }}
          >
            <span style={{ color: theme.accent, marginRight: 12 }}>0{i + 1}</span>
            {line}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

export const ShareCard: React.FC<AnyEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'light'} episodeNumber={props.episodeNumber}>
    <ShareCardInner ep={props} />
  </EditorialThemeProvider>
);
