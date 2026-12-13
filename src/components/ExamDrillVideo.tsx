import React from 'react';
import { AbsoluteFill, Series, useCurrentFrame } from 'remotion';
import type { ExamDrillEpisodePack, ExamDrillItem } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { ChapterRail } from './ChapterRail';
import { AudioWaveform, CircularTimer, DiagramCard, FONT_SANS, SafeAudio, SafeSfx } from './SharedPrimitives';

export function getExamDrillTotalFrames(ep: ExamDrillEpisodePack): number {
  const drillsF = ep.drills.reduce(
    (sum, d) => sum + d.promptAudio.frames + d.thinkFrames + d.answerAudio.frames + d.explainAudio.frames,
    0
  );
  return ep.introAudio.frames + ep.strategyDiagram.audio.frames + drillsF + ep.outroAudio.frames;
}

function resolveStage(ep: ExamDrillEpisodePack, f: number): string {
  let c = ep.introAudio.frames;
  if (f < c) return 'intro';
  c += ep.strategyDiagram.audio.frames;
  if (f < c) return 'strategy';
  const drillsF = ep.drills.reduce(
    (s, d) => s + d.promptAudio.frames + d.thinkFrames + d.answerAudio.frames + d.explainAudio.frames,
    0
  );
  if (f < c + drillsF) return 'drills';
  return 'summary';
}

const DrillSlide: React.FC<{
  ep: ExamDrillEpisodePack;
  drill: ExamDrillItem;
  phase: 'prompt' | 'think' | 'reveal';
}> = ({ ep, drill, phase }) => {
  const theme = useEditorialTheme();
  const isListeningBlind = ep.examMode === 'luisteren' && phase !== 'reveal';
  const isSpeaking = ep.examMode === 'spreken';
  const hasOptions = drill.options && drill.options.length >= 2 && ep.examMode !== 'schrijven' && !isSpeaking;

  return (
    <div style={{ padding: '32px 72px 140px 72px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 22, height: '100%' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <span style={{ padding: '8px 20px', borderRadius: 999, backgroundColor: theme.accentSoft, color: theme.accent, fontSize: 24, fontWeight: 800 }}>
          {drill.label}
        </span>
        <span style={{ fontSize: 24, fontWeight: 800, color: theme.secondaryAccent }}>
          DUO {ep.examMode.toUpperCase()} A2
        </span>
      </div>

      {/* Authentic DUO Document / Blind-Listen Audio / Writing Sheet Frame */}
      <div
        style={{
          borderRadius: 24,
          backgroundColor: theme.cardElevated,
          border: `2px solid ${theme.border}`,
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            padding: '12px 28px',
            backgroundColor: theme.cardSubtle,
            borderBottom: `1.5px solid ${theme.border}`,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            fontSize: 22,
            fontWeight: 800,
            color: theme.inkMuted,
          }}
        >
          <span>
            {ep.examMode === 'lezen'
              ? '📄 DUO LEZEN A2 · OFFICIAL NOTICE / EMAIL'
              : ep.examMode === 'luisteren'
                ? '🎧 DUO LUISTEREN A2 · AUDIO CLIP'
                : ep.examMode === 'schrijven'
                  ? '✍️ DUO SCHRIJVEN A2 · WRITING TASK'
                  : '🎙️ DUO SPREKEN A2 · EXAMINER PROMPT'}
          </span>
          <span>{drill.label}</span>
        </div>
        <div style={{ padding: '24px 32px' }}>
          {isListeningBlind ? (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 24 }}>
              <div style={{ fontSize: 32, fontWeight: 800, color: theme.accent }}>
                Listen carefully to the Dutch audio (transcript hidden until reveal)
              </div>
              <AudioWaveform active={phase === 'prompt'} barCount={14} height={54} />
            </div>
          ) : (
            <>
              <div style={{ fontSize: 34, fontWeight: 800, color: theme.ink, lineHeight: 1.32 }}>{drill.contextNl}</div>
              {phase === 'reveal' && (
                <div style={{ fontSize: 26, fontWeight: 500, color: theme.inkMuted, marginTop: 10 }}>{drill.contextEn}</div>
              )}
              {phase === 'reveal' && drill.clueHighlight && ep.examMode === 'lezen' && (
                <div style={{ marginTop: 12, display: 'inline-block', padding: '6px 16px', borderRadius: 10, backgroundColor: theme.accentSoft, color: theme.accent, fontSize: 24, fontWeight: 800 }}>
                  Clue: “{drill.clueHighlight}”
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Question */}
      <div style={{ fontSize: 38, fontWeight: 900, color: theme.ink }}>
        {drill.questionNl}
        <span style={{ fontSize: 26, fontWeight: 600, color: theme.inkMuted, marginLeft: 14 }}>({drill.questionEn})</span>
      </div>

      {/* MCQ Options (Lezen / Luisteren) */}
      {hasOptions && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {drill.options.slice(0, 3).map((opt, idx) => {
            const isCorrect = phase === 'reveal' && idx === drill.correctIndex;
            return (
              <div
                key={idx}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 18,
                  padding: '16px 24px',
                  borderRadius: 16,
                  backgroundColor: isCorrect ? theme.successSoft : theme.cardElevated,
                  border: `3px solid ${isCorrect ? theme.success : theme.border}`,
                }}
              >
                <span style={{ width: 42, height: 42, borderRadius: 10, backgroundColor: isCorrect ? theme.success : theme.accentSoft, color: isCorrect ? theme.onAccent : theme.accent, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 24, fontWeight: 900 }}>
                  {String.fromCharCode(65 + idx)}
                </span>
                <span style={{ fontSize: 28, fontWeight: 700, color: theme.ink }}>{opt}</span>
              </div>
            );
          })}
        </div>
      )}

      {/* Think Countdown vs Reveal Model Answer + Trap */}
      {phase === 'think' && (
        <CircularTimer
          totalFrames={drill.thinkFrames}
          label={isSpeaking ? '🎙️ Speak your Dutch answer out loud now!' : ep.examMode === 'schrijven' ? '✍️ Plan your 3 required points...' : 'Pick your answer...'}
        />
      )}

      {phase === 'reveal' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: 18 }}>
          <div style={{ padding: '20px 26px', borderRadius: 18, backgroundColor: theme.successSoft, border: `2px solid ${theme.success}` }}>
            <div style={{ fontSize: 22, fontWeight: 800, color: theme.success }}>✓ MODEL ANSWER / CLUE</div>
            <div style={{ fontSize: 30, fontWeight: 800, color: theme.ink, marginTop: 6 }}>{drill.modelAnswerNl}</div>
            <div style={{ fontSize: 24, fontWeight: 600, color: theme.inkSecondary, marginTop: 6 }}>Frame: {drill.reusableFrame}</div>
          </div>
          <div style={{ padding: '20px 26px', borderRadius: 18, backgroundColor: theme.secondarySoft, border: `2px solid ${theme.secondaryAccent}` }}>
            <div style={{ fontSize: 22, fontWeight: 800, color: theme.secondaryAccent }}>⚠ DUO EXAM TRAP</div>
            <div style={{ fontSize: 26, fontWeight: 700, color: theme.ink, marginTop: 6 }}>{drill.trapWarning}</div>
          </div>
        </div>
      )}
    </div>
  );
};

const ExamDrillInner: React.FC<{ ep: ExamDrillEpisodePack }> = ({ ep }) => {
  const frame = useCurrentFrame();
  const theme = useEditorialTheme();
  const stages = [
    { id: 'intro', label: 'Overview' },
    { id: 'strategy', label: 'Strategy' },
    { id: 'drills', label: `${ep.examMode.toUpperCase()} Drills` },
    { id: 'summary', label: 'Exam Tip' },
  ];

  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, display: 'flex', flexDirection: 'column' }}>
      <ChapterRail
        seriesTitle={ep.seriesTitle}
        episodeBadge={`A2 ${ep.examMode.toUpperCase()} · EP ${String(ep.episodeNumber).padStart(2, '0')}`}
        stages={stages}
        activeStageId={resolveStage(ep, frame)}
      />

      <div style={{ flex: 1, position: 'relative' }}>
        <Series>
          <Series.Sequence durationInFrames={ep.introAudio.frames}>
            <SafeAudio clip={ep.introAudio} />
            <SafeSfx src={ep.sfx?.introSting} volume={0.28} />
            <div style={{ padding: '72px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 26, height: '100%' }}>
              <div style={{ fontSize: 28, fontWeight: 800, color: theme.accent }}>{ep.moduleName}</div>
              <div style={{ fontSize: 64, fontWeight: 900, color: theme.ink, lineHeight: 1.12 }}>{ep.title}</div>
              <div style={{ fontSize: 34, color: theme.inkSecondary }}>{ep.subtitle}</div>
            </div>
          </Series.Sequence>

          <Series.Sequence durationInFrames={ep.strategyDiagram.audio.frames}>
            <SafeAudio clip={ep.strategyDiagram.audio} />
            <DiagramCard
              eyebrow={ep.strategyDiagram.eyebrow}
              title={ep.strategyDiagram.title}
              caption={ep.strategyDiagram.caption}
              svgSrc={ep.strategyDiagram.svgSrc}
              stepCount={4}
            />
          </Series.Sequence>

          {ep.drills.map((d) => (
            <Series.Sequence
              key={d.id}
              durationInFrames={d.promptAudio.frames + d.thinkFrames + d.answerAudio.frames + d.explainAudio.frames}
            >
              <Series>
                <Series.Sequence durationInFrames={d.promptAudio.frames}>
                  <SafeAudio clip={d.promptAudio} />
                  <DrillSlide ep={ep} drill={d} phase="prompt" />
                </Series.Sequence>
                <Series.Sequence durationInFrames={d.thinkFrames}>
                  <SafeSfx src={ep.sfx?.tick} volume={0.35} />
                  <DrillSlide ep={ep} drill={d} phase="think" />
                </Series.Sequence>
                <Series.Sequence durationInFrames={d.answerAudio.frames}>
                  <SafeAudio clip={d.answerAudio} />
                  <SafeSfx src={ep.sfx?.chime} volume={0.32} />
                  <DrillSlide ep={ep} drill={d} phase="reveal" />
                </Series.Sequence>
                <Series.Sequence durationInFrames={d.explainAudio.frames}>
                  <SafeAudio clip={d.explainAudio} />
                  <DrillSlide ep={ep} drill={d} phase="reveal" />
                </Series.Sequence>
              </Series>
            </Series.Sequence>
          ))}

          <Series.Sequence durationInFrames={ep.outroAudio.frames}>
            <SafeAudio clip={ep.outroAudio} />
            <div style={{ padding: '64px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 26, height: '100%' }}>
              <div style={{ fontSize: 28, fontWeight: 800, color: theme.success }}>EXAM-DAY PRO TIP</div>
              <div style={{ fontSize: 48, fontWeight: 900, color: theme.ink, lineHeight: 1.2 }}>{ep.examTip}</div>
              <div style={{ fontSize: 32, fontWeight: 700, color: theme.accent }}>Free full practice tests: {ep.guideUrl}</div>
            </div>
          </Series.Sequence>
        </Series>
      </div>
    </AbsoluteFill>
  );
};

export const ExamDrillVideo: React.FC<ExamDrillEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'light'} episodeNumber={props.episodeNumber}>
    <ExamDrillInner ep={props} />
  </EditorialThemeProvider>
);
