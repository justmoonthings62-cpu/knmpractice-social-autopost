import React from 'react';
import { Audio, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { useEditorialTheme } from '../theme/ThemeContext';
import type { AudioClipSpec } from '../data/types';

export const FONT_SANS = "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";

export const SafeAudio: React.FC<{ clip?: AudioClipSpec; volume?: number }> = ({ clip, volume = 1 }) => {
  if (!clip?.src) return null;
  return <Audio src={staticFile(clip.src)} volume={volume} />;
};

export const SafeSfx: React.FC<{ src?: string; volume?: number }> = ({ src, volume = 0.3 }) => {
  if (!src) return null;
  return <Audio src={staticFile(src)} volume={volume} />;
};

export const AudioWaveform: React.FC<{ active?: boolean; barCount?: number; height?: number }> = ({
  active = true,
  barCount = 16,
  height = 56,
}) => {
  const frame = useCurrentFrame();
  const theme = useEditorialTheme();
  const width = barCount * 18;
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
      {Array.from({ length: barCount }).map((_, idx) => {
        const wave = active ? Math.abs(Math.sin(frame * 0.28 + idx * 0.55)) : 0.22;
        const h = 10 + wave * (height - 14);
        return (
          <rect
            key={idx}
            x={idx * 18}
            y={(height - h) / 2}
            width={10}
            height={h}
            rx={5}
            fill={theme.accent}
            opacity={active ? 0.9 : 0.35}
          />
        );
      })}
    </svg>
  );
};

export const CircularTimer: React.FC<{ totalFrames: number; label: string }> = ({ totalFrames, label }) => {
  const frame = useCurrentFrame();
  const theme = useEditorialTheme();
  const progress = Math.min(1, Math.max(0, frame / Math.max(1, totalFrames)));
  const remainingSec = Math.max(1, Math.ceil(((1 - progress) * totalFrames) / 30));
  const r = 56;
  const circ = 2 * Math.PI * r;

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 28 }}>
      <svg width={136} height={136} viewBox="0 0 136 136">
        <circle cx={68} cy={68} r={r} fill="none" stroke={theme.cardSubtle} strokeWidth={12} />
        <circle
          cx={68}
          cy={68}
          r={r}
          fill="none"
          stroke={theme.accent}
          strokeWidth={12}
          strokeDasharray={circ}
          strokeDashoffset={circ * progress}
          strokeLinecap="round"
          transform="rotate(-90 68 68)"
        />
        <text
          x={68}
          y={78}
          textAnchor="middle"
          fontFamily={FONT_SANS}
          fontSize={38}
          fontWeight={900}
          fill={theme.ink}
        >
          {remainingSec}s
        </text>
      </svg>
      <div style={{ fontSize: 32, fontWeight: 700, color: theme.inkSecondary }}>{label}</div>
    </div>
  );
};

export const KaraokeSentence: React.FC<{ text: string; totalFrames: number; active: boolean }> = ({
  text,
  totalFrames,
  active,
}) => {
  const frame = useCurrentFrame();
  const theme = useEditorialTheme();
  const words = text.split(/\s+/).filter(Boolean);
  const activeIdx = active
    ? Math.min(words.length - 1, Math.floor((frame / Math.max(1, totalFrames - 12)) * words.length))
    : -1;

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14, lineHeight: 1.3 }}>
      {words.map((w, idx) => {
        const isCurrent = active && idx === activeIdx;
        const isSpoken = active && idx < activeIdx;
        return (
          <span
            key={`${w}-${idx}`}
            style={{
              fontSize: 54,
              fontWeight: 800,
              padding: '4px 12px',
              borderRadius: 12,
              backgroundColor: isCurrent ? theme.accent : 'transparent',
              color: isCurrent ? theme.onAccent : isSpoken ? theme.accent : theme.ink,
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};

export const DiagramCard: React.FC<{
  eyebrow: string;
  title: string;
  caption: string;
  svgSrc?: string;
  stepCount?: number;
}> = ({ eyebrow, title, caption, svgSrc, stepCount = 3 }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const theme = useEditorialTheme();
  const appear = spring({ frame, fps, config: { damping: 18 } });
  const totalSteps = Math.max(2, stepCount);
  const activeStep = Math.min(totalSteps - 1, Math.floor((frame / Math.max(1, durationInFrames)) * totalSteps));

  return (
    <div
      style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        padding: '32px 64px 140px 64px',
        opacity: interpolate(appear, [0, 1], [0.4, 1]),
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div style={{ fontSize: 24, fontWeight: 800, color: theme.accent, letterSpacing: '0.08em' }}>
          {eyebrow}
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          {Array.from({ length: totalSteps }).map((_, i) => (
            <div
              key={i}
              style={{
                padding: '6px 16px',
                borderRadius: 999,
                fontSize: 22,
                fontWeight: 800,
                backgroundColor: i === activeStep ? theme.accent : theme.cardSubtle,
                color: i === activeStep ? theme.onAccent : theme.inkMuted,
              }}
            >
              {i + 1}
            </div>
          ))}
        </div>
      </div>
      <div style={{ fontSize: 48, fontWeight: 900, color: theme.ink, marginTop: 8, marginBottom: 20 }}>
        {title}
      </div>
      <div
        style={{
          position: 'relative',
          backgroundColor: theme.cardElevated,
          borderRadius: 28,
          border: `2px solid ${theme.border}`,
          padding: 24,
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: 460,
          overflow: 'hidden',
        }}
      >
        {svgSrc ? (
          <>
            <Img src={staticFile(svgSrc)} style={{ width: '100%', maxWidth: 1280, height: 'auto' }} />
            <div
              style={{
                position: 'absolute',
                bottom: 12,
                left: `${(activeStep / totalSteps) * 100 + 2}%`,
                width: `${100 / totalSteps - 4}%`,
                height: 8,
                borderRadius: 999,
                backgroundColor: theme.accent,
              }}
            />
          </>
        ) : (
          <div style={{ fontSize: 30, color: theme.inkMuted }}>Diagram renders during episode prep</div>
        )}
      </div>
      <div style={{ fontSize: 28, fontWeight: 600, color: theme.inkSecondary, marginTop: 20 }}>
        {caption}
      </div>
    </div>
  );
};

export const QuizScene: React.FC<{
  question: string;
  options: [string, string, string];
  correctIndex: number;
  explanation: string;
  revealed: boolean;
  thinkFrames: number;
}> = ({ question, options, correctIndex, explanation, revealed, thinkFrames }) => {
  const theme = useEditorialTheme();
  const letters = ['A', 'B', 'C'];

  return (
    <div
      style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        padding: '36px 72px 140px 72px',
        gap: 28,
      }}
    >
      <div style={{ fontSize: 26, fontWeight: 800, color: theme.secondaryAccent, letterSpacing: '0.06em' }}>
        QUICK KNOWLEDGE CHECK
      </div>
      <div style={{ fontSize: 48, fontWeight: 900, color: theme.ink, lineHeight: 1.2 }}>{question}</div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
        {options.map((opt, idx) => {
          const isCorrect = revealed && idx === correctIndex;
          return (
            <div
              key={idx}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 22,
                padding: '22px 28px',
                borderRadius: 20,
                backgroundColor: isCorrect ? theme.successSoft : theme.cardElevated,
                border: `3px solid ${isCorrect ? theme.success : theme.border}`,
              }}
            >
              <span
                style={{
                  width: 48,
                  height: 48,
                  borderRadius: 12,
                  backgroundColor: isCorrect ? theme.success : theme.accentSoft,
                  color: isCorrect ? theme.onAccent : theme.accent,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: 26,
                  fontWeight: 900,
                }}
              >
                {letters[idx]}
              </span>
              <span style={{ fontSize: 32, fontWeight: 700, color: theme.ink }}>{opt}</span>
            </div>
          );
        })}
      </div>

      {revealed ? (
        <div
          style={{
            padding: '22px 28px',
            borderRadius: 20,
            backgroundColor: theme.accentSoft,
            border: `2px solid ${theme.accent}`,
            fontSize: 28,
            fontWeight: 700,
            color: theme.ink,
          }}
        >
          ✓ {explanation}
        </div>
      ) : (
        <CircularTimer totalFrames={thinkFrames} label="Pick your answer..." />
      )}
    </div>
  );
};
