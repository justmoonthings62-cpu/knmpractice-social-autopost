import React from 'react';
import { AbsoluteFill, Series } from 'remotion';
import type { ShortVideoPack } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { AudioWaveform, CircularTimer, FONT_SANS, SafeAudio, SafeSfx } from './SharedPrimitives';

export function getShortVideoTotalFrames(ep: ShortVideoPack): number {
  return ep.hookFrames + ep.promptAudio.frames + ep.thinkFrames + Math.max(90, ep.answerAudio.frames);
}

const ShortInner: React.FC<{ ep: ShortVideoPack }> = ({ ep }) => {
  const theme = useEditorialTheme();
  // Safe margins for IG Reels / YouTube Shorts / TikTok UI overlays
  const safeStyle: React.CSSProperties = {
    padding: '180px 110px 340px 72px',
    display: 'flex',
    flexDirection: 'column',
    justifyContent: 'center',
    gap: 32,
    height: '100%',
  };

  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, position: 'relative' }}>
      {/* Top Brand Pill */}
      <div
        style={{
          position: 'absolute',
          top: 96,
          left: 72,
          right: 72,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          zIndex: 5,
        }}
      >
        <span style={{ padding: '10px 22px', borderRadius: 999, backgroundColor: theme.accent, color: theme.onAccent, fontSize: 26, fontWeight: 900 }}>
          {ep.badge}
        </span>
        <span style={{ fontSize: 26, fontWeight: 800, color: theme.inkMuted }}>{ep.brandHandle}</span>
      </div>

      <Series>
        {/* BEAT 1: SCROLL-STOPPER HOOK */}
        <Series.Sequence durationInFrames={ep.hookFrames}>
          <SafeSfx src={ep.sfx?.introSting} volume={0.32} />
          <div style={safeStyle}>
            <div style={{ fontSize: 30, fontWeight: 800, color: theme.secondaryAccent }}>{ep.seriesTitle}</div>
            <div style={{ fontSize: 72, fontWeight: 900, color: theme.ink, lineHeight: 1.1 }}>{ep.hookHeadline}</div>
            <div style={{ fontSize: 32, fontWeight: 700, color: theme.accent }}>Wait for the 5-second test ↓</div>
          </div>
        </Series.Sequence>

        {/* BEAT 2: FEATURED PROMPT / AUDIO */}
        <Series.Sequence durationInFrames={ep.promptAudio.frames}>
          <SafeAudio clip={ep.promptAudio} />
          <div style={safeStyle}>
            <div style={{ padding: 34, borderRadius: 28, backgroundColor: theme.cardElevated, border: `2px solid ${theme.border}`, display: 'flex', flexDirection: 'column', gap: 18 }}>
              <div style={{ fontSize: 44, fontWeight: 900, color: theme.ink, lineHeight: 1.25 }}>{ep.promptHeadline}</div>
              {ep.promptSubtext && (
                <div style={{ fontSize: 32, fontWeight: 600, color: theme.inkSecondary }}>{ep.promptSubtext}</div>
              )}
              <AudioWaveform active={true} barCount={14} height={52} />
            </div>

            {ep.options && ep.options.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                {ep.options.slice(0, 3).map((opt, idx) => (
                  <div key={idx} style={{ padding: '20px 26px', borderRadius: 20, backgroundColor: theme.cardElevated, border: `2px solid ${theme.border}`, fontSize: 32, fontWeight: 700, color: theme.ink }}>
                    <span style={{ color: theme.accent, marginRight: 16 }}>{String.fromCharCode(65 + idx)}.</span>
                    {opt}
                  </div>
                ))}
              </div>
            )}
          </div>
        </Series.Sequence>

        {/* BEAT 3: 5-SECOND COUNTDOWN */}
        <Series.Sequence durationInFrames={ep.thinkFrames}>
          <SafeSfx src={ep.sfx?.tick} volume={0.35} />
          <div style={safeStyle}>
            <div style={{ fontSize: 46, fontWeight: 900, color: theme.ink, lineHeight: 1.2 }}>{ep.promptHeadline}</div>
            {ep.options && ep.options.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {ep.options.slice(0, 3).map((opt, idx) => (
                  <div key={idx} style={{ padding: '18px 24px', borderRadius: 18, backgroundColor: theme.cardElevated, border: `2px solid ${theme.border}`, fontSize: 30, fontWeight: 700, color: theme.ink }}>
                    <span style={{ color: theme.accent, marginRight: 14 }}>{String.fromCharCode(65 + idx)}.</span>
                    {opt}
                  </div>
                ))}
              </div>
            )}
            <CircularTimer totalFrames={ep.thinkFrames} label="Comment your answer!" />
          </div>
        </Series.Sequence>

        {/* BEAT 4: ANSWER REVEAL + SAVE CTA */}
        <Series.Sequence durationInFrames={Math.max(90, ep.answerAudio.frames)}>
          <SafeAudio clip={ep.answerAudio} />
          <SafeSfx src={ep.sfx?.chime} volume={0.34} />
          <div style={safeStyle}>
            <div style={{ fontSize: 32, fontWeight: 900, color: theme.success }}>✓ CORRECT ANSWER</div>
            <div style={{ padding: 36, borderRadius: 28, backgroundColor: theme.successSoft, border: `3px solid ${theme.success}`, fontSize: 50, fontWeight: 900, color: theme.ink, lineHeight: 1.2 }}>
              {ep.answerText}
            </div>
            <div style={{ padding: 26, borderRadius: 22, backgroundColor: theme.secondarySoft, border: `2px solid ${theme.secondaryAccent}`, fontSize: 30, fontWeight: 700, color: theme.ink }}>
              💡 {ep.tipText}
            </div>
            <div style={{ fontSize: 30, fontWeight: 800, color: theme.accent }}>
              Save this &amp; practice free at {ep.ctaUrl}
            </div>
          </div>
        </Series.Sequence>
      </Series>
    </AbsoluteFill>
  );
};

export const ShortVideo9x16: React.FC<ShortVideoPack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'dark'} episodeNumber={props.episodeNumber || 1}>
    <ShortInner ep={props} />
  </EditorialThemeProvider>
);
