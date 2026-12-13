import React from 'react';
import { AbsoluteFill, Series, useCurrentFrame } from 'remotion';
import type { ExplainerEpisodePack } from '../data/types';
import { EditorialThemeProvider, useEditorialTheme } from '../theme/ThemeContext';
import { ChapterRail } from './ChapterRail';
import { SvgIcon } from './SvgIcon';
import { DiagramCard, FONT_SANS, QuizScene, SafeAudio, SafeSfx } from './SharedPrimitives';

export function getExplainerTotalFrames(ep: ExplainerEpisodePack): number {
  const conceptsF = ep.concepts.reduce((a, c) => a + c.audio.frames, 0);
  const examplesF = ep.examples.reduce((a, e) => a + e.audio.frames, 0);
  return (
    ep.hookAudio.frames +
    conceptsF +
    ep.diagram.audio.frames +
    examplesF +
    ep.quiz.promptAudio.frames +
    ep.quiz.thinkFrames +
    ep.quiz.answerAudio.frames +
    ep.takeaway.audio.frames +
    ep.outroAudio.frames
  );
}

function resolveStage(ep: ExplainerEpisodePack, f: number): string {
  let c = ep.hookAudio.frames;
  if (f < c) return 'hook';
  c += ep.concepts.reduce((a, x) => a + x.audio.frames, 0);
  if (f < c) return 'concepts';
  c += ep.diagram.audio.frames;
  if (f < c) return 'diagram';
  c += ep.examples.reduce((a, x) => a + x.audio.frames, 0);
  if (f < c) return 'examples';
  c += ep.quiz.promptAudio.frames + ep.quiz.thinkFrames + ep.quiz.answerAudio.frames;
  if (f < c) return 'quiz';
  return 'takeaway';
}

const ExplainerInner: React.FC<{ ep: ExplainerEpisodePack }> = ({ ep }) => {
  const frame = useCurrentFrame();
  const theme = useEditorialTheme();
  const stages = [
    { id: 'hook', label: 'Hook' },
    { id: 'concepts', label: 'Concepts' },
    { id: 'diagram', label: 'How It Works' },
    { id: 'examples', label: 'Examples' },
    { id: 'quiz', label: 'Quiz' },
    { id: 'takeaway', label: 'Takeaway' },
  ];

  return (
    <AbsoluteFill style={{ backgroundColor: theme.canvas, fontFamily: FONT_SANS, display: 'flex', flexDirection: 'column' }}>
      <ChapterRail
        seriesTitle={ep.seriesTitle}
        episodeBadge={`EP ${String(ep.episodeNumber).padStart(2, '0')} · ${ep.moduleName}`}
        stages={stages}
        activeStageId={resolveStage(ep, frame)}
      />

      <div style={{ flex: 1, position: 'relative' }}>
        <Series>
          {/* HOOK */}
          <Series.Sequence durationInFrames={ep.hookAudio.frames}>
            <SafeAudio clip={ep.hookAudio} />
            <SafeSfx src={ep.sfx?.introSting} volume={0.28} />
            <div style={{ padding: '72px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28, height: '100%' }}>
              <div style={{ display: 'inline-flex', alignSelf: 'flex-start', padding: '12px 26px', borderRadius: 999, backgroundColor: theme.accentSoft, color: theme.accent, fontSize: 28, fontWeight: 900 }}>
                {ep.hookStat}
              </div>
              <div style={{ fontSize: 66, fontWeight: 900, color: theme.ink, lineHeight: 1.1 }}>{ep.title}</div>
              <div style={{ fontSize: 34, color: theme.inkSecondary, maxWidth: 1400 }}>{ep.subtitle}</div>
            </div>
          </Series.Sequence>

          {/* CONCEPTS */}
          {ep.concepts.map((c) => (
            <Series.Sequence key={c.id} durationInFrames={c.audio.frames}>
              <SafeAudio clip={c.audio} />
              <div style={{ padding: '56px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 28, height: '100%' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
                  <SvgIcon name={c.icon} size={38} color={theme.accent} />
                  <span style={{ fontSize: 28, fontWeight: 800, color: theme.accent }}>{c.tag}</span>
                </div>
                <div style={{ fontSize: 60, fontWeight: 900, color: theme.ink }}>{c.title}</div>
                <div style={{ fontSize: 36, color: theme.inkSecondary, lineHeight: 1.35 }}>{c.summary}</div>
                <div style={{ display: 'inline-flex', alignSelf: 'flex-start', padding: '18px 32px', borderRadius: 20, backgroundColor: theme.cardElevated, border: `2px solid ${theme.accent}`, fontSize: 32, fontWeight: 800, color: theme.accent }}>
                  {c.highlight}
                </div>
              </div>
            </Series.Sequence>
          ))}

          {/* DIAGRAM */}
          <Series.Sequence durationInFrames={ep.diagram.audio.frames}>
            <SafeAudio clip={ep.diagram.audio} />
            <DiagramCard
              eyebrow={ep.diagram.eyebrow}
              title={ep.diagram.title}
              caption={ep.diagram.caption}
              svgSrc={ep.diagram.svgSrc}
              stepCount={4}
            />
          </Series.Sequence>

          {/* EXAMPLES */}
          {ep.examples.map((ex) => (
            <Series.Sequence key={ex.id} durationInFrames={ex.audio.frames}>
              <SafeAudio clip={ex.audio} />
              <div style={{ padding: '56px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 26, height: '100%' }}>
                <div style={{ fontSize: 28, fontWeight: 800, color: theme.secondaryAccent }}>{ex.label}</div>
                <div style={{ fontSize: 56, fontWeight: 900, color: theme.ink }}>{ex.scenario}</div>
                <div style={{ padding: 36, borderRadius: 26, backgroundColor: theme.cardElevated, border: `2px solid ${theme.border}`, fontSize: 34, color: theme.inkSecondary, lineHeight: 1.4 }}>
                  {ex.outcome}
                </div>
              </div>
            </Series.Sequence>
          ))}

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

          {/* TAKEAWAY */}
          <Series.Sequence durationInFrames={ep.takeaway.audio.frames}>
            <SafeAudio clip={ep.takeaway.audio} />
            <div style={{ padding: '56px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 26, height: '100%' }}>
              <div style={{ fontSize: 28, fontWeight: 800, color: theme.success }}>KEY TAKEAWAY</div>
              <div style={{ fontSize: 58, fontWeight: 900, color: theme.ink }}>{ep.takeaway.headline}</div>
              <div style={{ fontSize: 34, color: theme.inkSecondary }}>{ep.takeaway.body}</div>
              <div style={{ padding: '22px 32px', borderRadius: 20, backgroundColor: theme.successSoft, border: `2px solid ${theme.success}`, fontSize: 30, fontWeight: 800, color: theme.ink }}>
                Next Action: {ep.takeaway.actionItem}
              </div>
            </div>
          </Series.Sequence>

          {/* OUTRO */}
          <Series.Sequence durationInFrames={ep.outroAudio.frames}>
            <SafeAudio clip={ep.outroAudio} />
            <div style={{ padding: '72px 84px 140px 84px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 24, height: '100%' }}>
              <div style={{ fontSize: 28, fontWeight: 800, color: theme.accent }}>THANKS FOR WATCHING</div>
              <div style={{ fontSize: 60, fontWeight: 900, color: theme.ink }}>{ep.seriesTitle}</div>
              <div style={{ fontSize: 34, color: theme.inkSecondary }}>Subscribe for more visual explainers.</div>
            </div>
          </Series.Sequence>
        </Series>
      </div>
    </AbsoluteFill>
  );
};

export const ExplainerVideo: React.FC<ExplainerEpisodePack> = (props) => (
  <EditorialThemeProvider mode={props.theme || 'dark'} episodeNumber={props.episodeNumber}>
    <ExplainerInner ep={props} />
  </EditorialThemeProvider>
);
