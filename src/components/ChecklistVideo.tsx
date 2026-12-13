import React from 'react';
import { AbsoluteFill, Series, useCurrentFrame } from 'remotion';
import type { ChecklistEpisodePack } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { ChapterRail } from './ChapterRail';
import { SvgIcon } from './SvgIcon';
import { DiagramCard, FONT_SANS, QuizScene, SafeAudio, SafeSfx } from './SharedPrimitives';

export function getChecklistTotalFrames(ep: ChecklistEpisodePack): number {
  return (
    ep.introAudio.frames +
    ep.checklistAudio.frames +
    ep.diagramAudio.frames +
    ep.termsAudio.frames +
    ep.quiz.promptAudio.frames +
    ep.quiz.thinkFrames +
    ep.quiz.answerAudio.frames +
    ep.outroAudio.frames
  );
}

function resolveStage(ep: ChecklistEpisodePack, f: number): string {
  let c = ep.introAudio.frames;
  if (f < c) return 'overview';
  c += ep.checklistAudio.frames;
  if (f < c) return 'checklist';
  c += ep.diagramAudio.frames;
  if (f < c) return 'workflow';
  c += ep.termsAudio.frames;
  if (f < c) return 'terms';
  return 'quiz';
}

const ChecklistInner: React.FC<{ ep: ChecklistEpisodePack }> = ({ ep }) => {
  const frame = useCurrentFrame();
  const theme = useEditorialTheme();
  const stages = [
    { id: 'overview', label: 'Overview' },
    { id: 'checklist', label: 'Requirements' },
    { id: 'workflow', label: 'Process' },
    { id: 'terms', label: 'Key Terms' },
    { id: 'quiz', label: 'Quiz' },
  ];

  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, display: 'flex', flexDirection: 'column' }}>
      <ChapterRail
        seriesTitle={ep.seriesTitle}
        episodeBadge={`STEP ${ep.episodeNumber}/${ep.totalSteps}`}
        stages={stages}
        activeStageId={resolveStage(ep, frame)}
      />

      <div style={{ flex: 1, position: 'relative' }}>
        <Series>
          {/* INTRO */}
          <Series.Sequence durationInFrames={ep.introAudio.frames}>
            <SafeAudio clip={ep.introAudio} />
            <SafeSfx src={ep.sfx?.introSting} volume={0.28} />
            <div style={{ padding: '72px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 26, height: '100%' }}>
              <div style={{ display: 'inline-flex', alignSelf: 'flex-start', padding: '10px 24px', borderRadius: 999, backgroundColor: theme.secondarySoft, color: theme.secondaryAccent, fontSize: 28, fontWeight: 800 }}>
                DEADLINE: {ep.deadline}
              </div>
              <div style={{ fontSize: 64, fontWeight: 900, color: theme.ink, lineHeight: 1.12 }}>{ep.title}</div>
              <div style={{ fontSize: 34, color: theme.inkSecondary }}>{ep.subtitle}</div>
            </div>
          </Series.Sequence>

          {/* REQUIREMENTS GRID */}
          <Series.Sequence durationInFrames={ep.checklistAudio.frames}>
            <SafeAudio clip={ep.checklistAudio} />
            <div style={{ padding: '44px 72px 140px 72px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28, height: '100%' }}>
              <div style={{ fontSize: 44, fontWeight: 900, color: theme.ink }}>What You Need Ready</div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
                {ep.requirements.map((req) => (
                  <div key={req.id} style={{ padding: 32, borderRadius: 24, backgroundColor: theme.cardElevated, border: `2px solid ${theme.border}`, display: 'flex', flexDirection: 'column', gap: 12 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
                      <SvgIcon name={req.icon} size={32} color={theme.accent} />
                      <span style={{ fontSize: 24, fontWeight: 800, color: theme.accent }}>{req.badge}</span>
                    </div>
                    <div style={{ fontSize: 34, fontWeight: 800, color: theme.ink }}>{req.title}</div>
                    <div style={{ fontSize: 26, color: theme.inkSecondary }}>{req.detail}</div>
                  </div>
                ))}
              </div>
            </div>
          </Series.Sequence>

          {/* WORKFLOW DIAGRAM */}
          <Series.Sequence durationInFrames={ep.diagramAudio.frames}>
            <SafeAudio clip={ep.diagramAudio} />
            <DiagramCard eyebrow={ep.diagramEyebrow} title={ep.diagramTitle} caption={ep.diagramCaption} svgSrc={ep.diagramSvg} stepCount={4} />
          </Series.Sequence>

          {/* KEY TERMS */}
          <Series.Sequence durationInFrames={ep.termsAudio.frames}>
            <SafeAudio clip={ep.termsAudio} />
            <div style={{ padding: '44px 72px 140px 72px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 24, height: '100%' }}>
              <div style={{ fontSize: 44, fontWeight: 900, color: theme.ink }}>Key Official Terms</div>
              {ep.keyTerms.map((kt, idx) => (
                <div key={idx} style={{ padding: '26px 34px', borderRadius: 22, backgroundColor: theme.cardElevated, border: `2px solid ${theme.border}`, display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 24 }}>
                  <div>
                    <div style={{ fontSize: 38, fontWeight: 900, color: theme.accent }}>{kt.term}</div>
                    <div style={{ fontSize: 24, color: theme.inkMuted }}>({kt.pronunciationTip})</div>
                  </div>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: 32, fontWeight: 800, color: theme.ink }}>{kt.meaning}</div>
                    <div style={{ fontSize: 26, color: theme.inkSecondary }}>{kt.context}</div>
                  </div>
                </div>
              ))}
            </div>
          </Series.Sequence>

          {/* QUIZ */}
          <Series.Sequence durationInFrames={ep.quiz.promptAudio.frames + ep.quiz.thinkFrames}>
            <SafeAudio clip={ep.quiz.promptAudio} />
            <QuizScene
              question={ep.quiz.question}
              options={ep.quiz.options}
              correctIndex={ep.quiz.correctIndex}
              explanation={ep.quiz.explanation}
              revealed={false}
              thinkFrames={ep.quiz.thinkFrames}
            />
          </Series.Sequence>
          <Series.Sequence durationInFrames={ep.quiz.answerAudio.frames}>
            <SafeAudio clip={ep.quiz.answerAudio} />
            <SafeSfx src={ep.sfx?.chime} volume={0.32} />
            <QuizScene
              question={ep.quiz.question}
              options={ep.quiz.options}
              correctIndex={ep.quiz.correctIndex}
              explanation={ep.quiz.explanation}
              revealed={true}
              thinkFrames={ep.quiz.thinkFrames}
            />
          </Series.Sequence>

          {/* OUTRO */}
          <Series.Sequence durationInFrames={ep.outroAudio.frames}>
            <SafeAudio clip={ep.outroAudio} />
            <div style={{ padding: '72px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 24, height: '100%' }}>
              <div style={{ fontSize: 28, fontWeight: 800, color: theme.success }}>✓ STEP {ep.episodeNumber} COMPLETE</div>
              <div style={{ fontSize: 58, fontWeight: 900, color: theme.ink }}>{ep.guideUrl}</div>
              <div style={{ fontSize: 34, color: theme.inkSecondary }}>Continue to Step {ep.episodeNumber + 1} in the playlist.</div>
            </div>
          </Series.Sequence>
        </Series>
      </div>
    </AbsoluteFill>
  );
};

export const ChecklistVideo: React.FC<ChecklistEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'light'} episodeNumber={props.episodeNumber}>
    <ChecklistInner ep={props} />
  </EditorialThemeProvider>
);
